"""
engine.py - Autonomous YouTube Multi-Tab Live Chat & SpikeSignals Promo Engine

Option 1: Multi-Tab Concurrent Cycling
Continuously monitors configured YouTube trading channels. When multiple creators
are streaming simultaneously, the engine manages dedicated browser tabs for each
live channel concurrently (up to max_concurrent_streams), cycling through each
live chatroom with a staggered 1-minute cadence to maximize SpikeSignals brand
visibility across all trading rooms without triggering rate limits.

Safety Systems:
  • Micro-Breather      — human-like pause every N messages to avoid velocity flags
  • Circuit Breaker     — ejects channels with N consecutive post failures
  • Velocity Guard      — detects YouTube "too fast" warnings; halts all posting
  • Exponential Backoff — on failure, retries after 10s → 30s → 60s before giving up
  • Session Blacklist   — temporarily bans channels that tripped the circuit breaker
"""

import time
import random
import threading
import logging
from typing import Dict, Any, Optional, List

from .config import config
from .database import (
    add_log,
    record_stream_detected,
    mark_stream_ended,
    record_chat_message,
    get_stream_messages_count,
    get_messages_today_count,
    get_stats,
    sync_monitored_channels,
    update_channel_status,
)
from .browser_controller import controller
from .comment_generator import generator

logger = logging.getLogger("youtube_engine.engine")


class YouTubeEngine:
    def __init__(self):
        self.state: str = "stopped"  # stopped | running | paused | cooldown | velocity_guard
        self.activity: str = "Idle"
        self.is_running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Dictionary of active live stream tabs: stream_key -> stream metadata dict
        self._active_tabs: Dict[str, Dict[str, Any]] = {}

        # Global live search keyword cycling index
        self._keyword_idx: int = 0

        # ── Safety Tracking ────────────────────────────────────────────────
        # Global message counter for micro-breather trigger
        self._messages_since_last_breather: int = 0
        self._last_breather_at: float = 0.0

        # Session-level channel blacklist: channel_handle -> unix timestamp when ban expires
        self._session_blacklist: Dict[str, float] = {}

        # Velocity guard: when YouTube rate-limits us, pause ALL posting until this time
        self._velocity_guard_until: float = 0.0

        # Timestamp of last live stream discovery run (prevents redundant discovery loops)
        self._last_discovery_time: float = 0.0

        # Safety status exposed to dashboard
        self.safety_status: Dict[str, Any] = {
            "circuit_breaker_enabled": config.circuit_breaker_enabled,
            "velocity_guard_active": False,
            "velocity_guard_expires_at": None,
            "last_breather_at": None,
            "messages_since_breather": 0,
            "blacklisted_channels": [],
        }

    def _get_next_search_keyword(self) -> str:
        """Cycles through configured global search keywords for active live stream discovery."""
        kws = config.global_keywords
        if not kws:
            return "crypto live"
        kw = kws[self._keyword_idx % len(kws)]
        self._keyword_idx += 1
        return kw

    def start(self) -> bool:
        """Starts the autonomous YouTube multi-tab live chat monitoring loop in a background thread."""
        if self.is_running:
            logger.info("YouTube Engine is already running.")
            return True

        self.is_running = True
        self.state = "running"
        self.activity = "Starting multi-tab live channel monitoring..."
        self._stop_event.clear()

        # Reset safety counters on fresh start
        self._messages_since_last_breather = 0
        self._velocity_guard_until = 0.0
        self._session_blacklist.clear()

        # Sync target channels into DB
        sync_monitored_channels(config.target_channels)

        self._thread = threading.Thread(target=self._run_loop, name="YouTubeEngineThread", daemon=True)
        self._thread.start()
        add_log("INFO", "Autonomous YouTube Multi-Tab SpikeSignals Engine started", {
            "channels": config.target_channels,
            "max_concurrent": config.max_concurrent_streams
        })
        return True

    def comment_single_video(self, video_url: str, comment_text: Optional[str] = None, dry_run: Optional[bool] = None) -> Dict[str, Any]:
        """Manually posts a comment to a specific YouTube video or live chat."""
        is_dry = config.dry_run if dry_run is None else dry_run
        text = (comment_text or "").strip() or generator.generate_live_chat()

        # Clean text to fit YouTube live chat constraint (<200 chars)
        if len(text) > 195:
            text = text[:192] + "..."

        vid = ""
        if "watch?v=" in video_url:
            vid = video_url.split("watch?v=")[1].split("&")[0]
        elif "/live/" in video_url:
            vid = video_url.split("/live/")[1].split("?")[0]
        else:
            vid = video_url.rstrip("/").split("/")[-1]

        if is_dry:
            record_chat_message(
                video_id=vid,
                channel_handle="@manual_test",
                stream_title="Manual Test Video",
                message_text=text,
                mode="dry_run",
                status="sent"
            )
            add_log("INFO", f"[DRY RUN] Would comment on YouTube video {video_url}: '{text}'")
            return {
                "success": True,
                "mode": "dry_run",
                "post_url": video_url,
                "comment_text": text,
                "message": f"[DRY RUN] Would comment on YouTube video {video_url}: '{text}'"
            }

        # Live execution
        try:
            if not controller.is_alive():
                controller.start(headless=config.headless)

            tab_info = controller.open_stream_tab(video_url)
            if not tab_info:
                return {"success": False, "error": f"Failed to open YouTube video URL: {video_url}"}

            page = tab_info.get("page")
            res = controller.post_live_chat_message(message=text, page=page, dry_run=False)
            is_success = res.get("status") == "success"

            record_chat_message(
                video_id=vid,
                channel_handle=tab_info.get("channel_handle") or "@youtube",
                stream_title=tab_info.get("stream_title") or "YouTube Video",
                message_text=text,
                mode="live",
                status="success" if is_success else "failed",
                error_message=res.get("error") if not is_success else None
            )

            if is_success:
                add_log("INFO", f"✅ Successfully posted comment to YouTube: {video_url}")
                return {"success": True, "post_url": video_url, "message": "Comment placed on YouTube video!"}
            else:
                return {"success": False, "error": res.get("error", "Failed to submit comment inside chat frame")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def stop(self) -> bool:
        """Signals the autonomous loop to stop and waits for the thread to finish cleanly."""
        if not self.is_running:
            return True

        self.is_running = False
        self.state = "stopping"
        self.activity = "Stopping..."
        self._stop_event.set()

        # Allow the worker thread to close its own tabs and browser (same greenlet thread)
        if self._thread and self._thread.is_alive() and threading.current_thread() != self._thread:
            self._thread.join(timeout=5.0)

        self.state = "stopped"
        self.activity = "Stopped"
        add_log("INFO", "YouTube Multi-Tab Live Chat Engine stopped")
        return True

    def get_status(self) -> Dict[str, Any]:
        """Returns live telemetry, active concurrent tabs, and operational state."""
        active_list = []
        for ch, s in self._active_tabs.items():
            active_list.append({
                "channel_handle": ch,
                "channel_name": s.get("channel_name", ch),
                "stream_title": s.get("stream_title", "Live Stream"),
                "video_id": s.get("video_id"),
                "stream_url": s.get("stream_url"),
                "messages_sent": s.get("messages_sent", 0),
                "consecutive_fails": s.get("consecutive_fails", 0),
            })

        # Update live safety snapshot
        now = time.time()
        self.safety_status["velocity_guard_active"] = now < self._velocity_guard_until
        self.safety_status["velocity_guard_expires_at"] = (
            self._velocity_guard_until if now < self._velocity_guard_until else None
        )
        self.safety_status["messages_since_breather"] = self._messages_since_last_breather
        self.safety_status["last_breather_at"] = self._last_breather_at or None
        self.safety_status["blacklisted_channels"] = [
            {"channel": ch, "expires_at": exp}
            for ch, exp in self._session_blacklist.items()
            if exp > now
        ]

        return {
            "state": self.state,
            "activity": self.activity,
            # Nullable until the worker has performed an actual YouTube check.
            # A persisted profile directory alone is not authentication proof.
            "logged_in": controller.get_cached_login_state(),
            "active_streams_count": len(self._active_tabs),
            "active_streams": active_list,
            "messages_today": get_messages_today_count(),
            "daily_message_limit": config.daily_message_limit,
            "max_messages_per_stream": config.max_messages_per_stream,
            "max_concurrent_streams": config.max_concurrent_streams,
            "target_channels": config.target_channels,
            "engine_mode": config.engine_mode,
            "warmup_mode": config.warmup_mode,
            "dry_run": config.dry_run,
            "browser_active": controller.is_active,
            "min_delay_seconds": config.min_delay_seconds,
            "max_delay_seconds": config.max_delay_seconds,
            "discovery_mode": config.discovery_mode,
            "global_keywords": config.global_keywords,
            "safety": self.safety_status,
        }

    # ── Autonomous Multi-Tab Worker Loop ──────────────────────────────────────

    def _run_loop(self):
        """
        Multi-Tab Concurrent Cycling Loop:
        1. Prunes inactive, completed, or concluded stream tabs.
        2. Discovers newly active streams up to max_concurrent_streams.
        3. Staggers SpikeSignals promos across all open stream tabs within each 60s cycle.

        Safety gates applied at each posting step:
          - Velocity guard check (engine-wide pause if YouTube flags "too fast")
          - Micro-breather after every N messages (configurable)
          - Circuit breaker per channel (eject after N consecutive failures)
          - Exponential back-off retry on each failed message (up to 3 retries)
          - Session blacklist for channels that tripped the circuit breaker
        """
        logger.info(
            "YouTube Multi-Tab Engine worker loop initiated (Max concurrent: %d, "
            "Breather every %d msgs, Circuit breaker: %s).",
            config.max_concurrent_streams,
            config.breather_every_n_messages,
            "ON" if config.circuit_breaker_enabled else "OFF",
        )

        # Perform the real account check from the Playwright worker thread
        # before looking for streams. Without this gate the UI can claim a
        # connection while every chat composer remains unavailable.
        if not controller.start():
            self.state = "stopped"
            self.activity = "Unable to start the YouTube browser."
            self.is_running = False
            add_log("ERROR", "YouTube engine did not start: browser unavailable")
            return
        if not controller.is_logged_in():
            self.state = "authentication_required"
            self.activity = "Google/YouTube sign-in is required before live-chat checks can run."
            self.is_running = False
            add_log("WARNING", "YouTube engine stopped: Google/YouTube sign-in is required")
            controller.close()
            return

        while self.is_running and not self._stop_event.is_set():
            try:
                # ── Gate 1: Velocity Guard (engine-wide posting pause) ─────────
                now = time.time()
                if now < self._velocity_guard_until:
                    remaining = int(self._velocity_guard_until - now)
                    self.state = "velocity_guard"
                    self.activity = f"🛡️ Velocity guard active — pausing all posts for {remaining}s to avoid rate-limit strike."
                    logger.warning("Velocity guard active. Pausing all posting for %ds.", remaining)
                    self._sleep_with_cancel(min(60, remaining))
                    continue

                    # ── Gate 2: Daily limit (opt-in only; 0 = unlimited) ──────────
                if config.daily_message_limit > 0:
                    today_count = get_messages_today_count()
                    if today_count >= config.daily_message_limit:
                        self.state = "cooldown"
                        self.activity = f"Daily limit reached ({today_count}/{config.daily_message_limit}). Resting until tomorrow."
                        self._sleep_with_cancel(300)
                        continue

                self.state = "running"
                channels = config.target_channels
                if not channels:
                    self.activity = "No target channels configured in YT_TARGET_CHANNELS."
                    self._sleep_with_cancel(30)
                    continue

                # ── Step 2: Prune Concluded Tabs (Closes only when stream ends) ─
                for ch, stream_info in list(self._active_tabs.items()):
                    video_id = stream_info.get("video_id")
                    tab_page = stream_info.get("page")
                    ch_name = stream_info.get("channel_name", ch)

                    # Check if stream has ended (require 2 consecutive checks to avoid false positives)
                    if not controller.is_stream_live(tab_page):
                        stream_info["offline_checks"] = stream_info.get("offline_checks", 0) + 1
                        if stream_info["offline_checks"] >= 2:
                            logger.info("Live broadcast confirmed ended for %s (%s). Closing tab.", ch_name, video_id)
                            add_log("INFO", f"Stream ended for {ch_name}", {"video_id": video_id})
                            if video_id:
                                mark_stream_ended(video_id)
                            controller.close_tab(tab_page)
                            del self._active_tabs[ch]
                        else:
                            logger.warning("Stream on %s reported offline (check 1/2) - will re-verify next cycle before closing.", ch_name)
                        continue
                    else:
                        stream_info["offline_checks"] = 0

                    # Optional per-stream cap (only if explicitly set > 0; 0 = unlimited continuous)
                    if config.max_messages_per_stream > 0 and stream_info.get("messages_sent", 0) >= config.max_messages_per_stream:
                        logger.info("Stream message cap reached for %s. Closing tab.", ch_name)
                        controller.close_tab(tab_page)
                        del self._active_tabs[ch]
                        continue

                # ── Step 3: Discover New Live Streams Up to Capacity ───────────
                available_slots = config.max_concurrent_streams - len(self._active_tabs)
                now = time.time()
                # Run discovery only if we have 0 active tabs OR at least 300s passed since last discovery
                # This guarantees that active rooms get continuous 60s commenting cadence without being blocked
                should_discover = available_slots > 0 and (
                    len(self._active_tabs) == 0 or (now - self._last_discovery_time) >= 300
                )
                if should_discover:
                    self._last_discovery_time = now

                    # ── Option 1: Global Live Stream Search (Any creator streaming live worldwide) ──
                    if config.discovery_mode in ("global", "hybrid"):
                        search_kw = self._get_next_search_keyword()
                        self.activity = f"Searching global live streams for '{search_kw}'..."
                        global_streams = controller.search_global_live_streams(search_kw, limit=max(4, available_slots * 2))

                        for sm in global_streams:
                            if not self.is_running or self._stop_event.is_set():
                                break
                            if len(self._active_tabs) >= config.max_concurrent_streams:
                                break

                            vid = sm.get("video_id")
                            if not vid:
                                continue

                            # Skip if this stream is already open in an active tab
                            if any(t.get("video_id") == vid for t in self._active_tabs.values()):
                                continue

                            ch_name = sm.get("channel_name", "Creator")
                            # Skip if blacklisted
                            if ch_name in self._session_blacklist and self._session_blacklist[ch_name] > now:
                                continue

                            logger.info("🌍 Opening global live stream: %s | Title: '%s' | URL: %s",
                                        ch_name, sm.get("stream_title", "")[:40], sm.get("stream_url"))
                            stream_data = controller.open_stream_tab(sm["stream_url"])
                            if stream_data:
                                stream_data["messages_sent"] = 0
                                stream_data["last_sent_at"] = 0.0
                                stream_data["consecutive_fails"] = 0
                                stream_data["channel_name"] = ch_name
                                stream_data["stream_title"] = sm.get("stream_title", "Live Stream")

                                tab_key = vid
                                self._active_tabs[tab_key] = stream_data
                                record_stream_detected(
                                    stream_data["video_id"],
                                    ch_name,
                                    stream_data["stream_title"],
                                    stream_data["stream_url"]
                                )
                                logger.info("🟢 GLOBAL LIVE STREAM ARMED: %s | Active tabs now: %d/%d",
                                            ch_name, len(self._active_tabs), config.max_concurrent_streams)
                                add_log("INFO", f"Armed global live stream for {ch_name}", {"video_id": vid, "title": stream_data["stream_title"]})

                                available_slots = config.max_concurrent_streams - len(self._active_tabs)
                                if available_slots <= 0:
                                    break

                                self._sleep_with_cancel(random.uniform(1.5, 2.5))

                    # ── Option 2: Target Channels (Verified catalog fallback) ──
                    available_slots = config.max_concurrent_streams - len(self._active_tabs)
                    if available_slots > 0 and config.discovery_mode in ("channels", "hybrid"):
                        for ch in channels:
                            if not self.is_running or self._stop_event.is_set():
                                break
                            if any(t.get("channel_handle") == ch for t in self._active_tabs.values()):
                                continue

                            # Skip channels that are session-blacklisted
                            if ch in self._session_blacklist and self._session_blacklist[ch] > now:
                                continue

                            logger.debug("Checking live status for %s ...", ch)
                            stream_data = controller.open_stream_tab(ch)
                            update_channel_status(ch, is_live=bool(stream_data))

                            if stream_data:
                                stream_data["messages_sent"] = 0
                                stream_data["last_sent_at"] = 0.0
                                stream_data["consecutive_fails"] = 0
                                tab_key = stream_data["video_id"]
                                self._active_tabs[tab_key] = stream_data
                                record_stream_detected(
                                    stream_data["video_id"],
                                    stream_data["channel_handle"],
                                    stream_data["stream_title"],
                                    stream_data["stream_url"]
                                )
                                logger.info("🟢 TARGET CHANNEL STREAM ARMED: %s | Active tabs now: %d/%d",
                                            stream_data["channel_name"], len(self._active_tabs), config.max_concurrent_streams)
                                add_log("INFO", f"Opened live stream tab for {stream_data['channel_name']}", {"video_id": stream_data["video_id"]})

                                available_slots = config.max_concurrent_streams - len(self._active_tabs)
                                if available_slots <= 0:
                                    break

                            self._sleep_with_cancel(random.uniform(1.8, 3.2))

                # ── Step 4: No Streams Active -> Sweep Pause ──────────────────
                if not self._active_tabs:
                    interval = config.check_interval_seconds
                    self.activity = f"No channels currently live. Next sweep in {interval}s..."
                    logger.debug("No live streams detected across %d channels. Sleeping %ds.", len(channels), interval)
                    self._sleep_with_cancel(interval)
                    continue

                # ── Step 5: Micro-Breather Check ──────────────────────────────
                if (config.breather_every_n_messages > 0 and
                        self._messages_since_last_breather >= config.breather_every_n_messages):
                    breather_secs = random.randint(config.breather_min_seconds, config.breather_max_seconds)
                    self.state = "cooldown"
                    self.activity = (
                        f"☕ Human-like breather after {self._messages_since_last_breather} messages. "
                        f"Resuming in {breather_secs}s..."
                    )
                    logger.info(
                        "☕ Micro-breather triggered after %d messages. Pausing for %ds to stay human-like.",
                        self._messages_since_last_breather, breather_secs
                    )
                    add_log("INFO", f"Micro-breather: pausing {breather_secs}s after {self._messages_since_last_breather} messages")
                    self._last_breather_at = time.time()
                    self._messages_since_last_breather = 0
                    self.safety_status["last_breather_at"] = self._last_breather_at
                    self._sleep_with_cancel(breather_secs)
                    self.state = "running"
                    continue

                # ── Step 6: Multi-Tab Staggered Promotional Broadcast ─────────
                active_count = len(self._active_tabs)
                # Calculate stagger delay between tabs so each stream gets ~1 message every minute (60s)
                target_cycle = config.cycle_interval_seconds
                delay_between_tabs = max(config.min_delay_seconds, int(target_cycle / max(1, active_count)))

                logger.info("🔁 Executing Multi-Tab Cycle across %d live rooms (Stagger delay: %ds per room)", active_count, delay_between_tabs)

                for ch, stream_info in list(self._active_tabs.items()):
                    if not self.is_running or self._stop_event.is_set():
                        break

                    # Re-check velocity guard before each individual post
                    if time.time() < self._velocity_guard_until:
                        break  # Break inner loop; outer loop will handle the guard

                    tab_page = stream_info.get("page")
                    video_id = stream_info.get("video_id")
                    ch_handle = stream_info.get("channel_handle", ch)
                    stream_title = stream_info.get("stream_title", "Live Stream")
                    ch_name = stream_info.get("channel_name", ch_handle)

                    # Verify tab is healthy and open
                    if not tab_page or tab_page.is_closed():
                        logger.info("Tab for %s was closed. Removing from active tabs.", ch_name)
                        del self._active_tabs[ch]
                        continue

                    # Read real-time chat context from this specific tab
                    recent_chat = controller.get_recent_chat_messages(page=tab_page, limit=5)

                    # Generate attractive SpikeSignals promo
                    promo_text = generator.generate_live_chat(
                        stream_title=stream_title,
                        channel_name=ch_name,
                        recent_chat_messages=recent_chat
                    )

                    self.activity = f"Posting to {ch_name} ({active_count} rooms live): '{promo_text[:40]}...'"

                    # ── Exponential Back-off Retry Loop ───────────────────────
                    result = self._post_with_retry(promo_text, tab_page, ch_name)

                    status = result.get("status", "failed")
                    error_msg = result.get("error")
                    mode = result.get("mode", "live")

                    record_chat_message(
                        video_id=video_id,
                        channel_handle=ch_handle,
                        stream_title=stream_title,
                        message_text=promo_text,
                        mode=mode,
                        status=status,
                        error_message=error_msg
                    )

                    # Only a confirmed message increments this counter. A
                    # skipped/restricted room is not a posted comment.
                    if status == "success":
                        stream_info["messages_sent"] = stream_info.get("messages_sent", 0) + 1
                    stream_info["last_sent_at"] = time.time()

                    if status == "success":
                        stream_info["consecutive_fails"] = 0  # Reset circuit breaker on success
                        stream_info["skip_count"] = 0
                        stream_info["offline_checks"] = 0
                        self._messages_since_last_breather += 1
                        today_total = get_messages_today_count()
                        logger.info(
                            "✅ [%s] Post #%d sent | breather_counter=%d | total_today=%d",
                            ch_name, stream_info["messages_sent"],
                            self._messages_since_last_breather, today_total
                        )

                    elif status == "velocity_warning":
                        # YouTube rate-limited us globally — trigger engine-wide guard
                        guard_secs = config.velocity_guard_pause_seconds
                        self._velocity_guard_until = time.time() + guard_secs
                        logger.warning(
                            "🚨 VELOCITY WARNING from YouTube on %s! Engine-wide posting paused for %ds.",
                            ch_name, guard_secs
                        )
                        add_log("WARNING", f"Velocity guard triggered on {ch_name}. Pausing {guard_secs}s.", error_msg)
                        stream_info["consecutive_fails"] = stream_info.get("consecutive_fails", 0) + 1
                        break  # Stop posting this cycle; outer loop handles the guard

                    elif status in ("failed", "silent_drop"):
                        stream_info["consecutive_fails"] = stream_info.get("consecutive_fails", 0) + 1
                        fails = stream_info["consecutive_fails"]
                        logger.warning("⚠️ Post %s on %s (consecutive_fails=%d): %s", status, ch_name, fails, error_msg)

                        # ── Circuit Breaker ────────────────────────────────────
                        if config.circuit_breaker_enabled and fails >= config.circuit_breaker_max_fails:
                            ban_until = time.time() + config.circuit_breaker_cooldown_seconds
                            self._session_blacklist[ch] = ban_until
                            if video_id:
                                self._session_blacklist[video_id] = ban_until
                            logger.error(
                                "🔴 CIRCUIT BREAKER TRIPPED for %s after %d consecutive failures. "
                                "Channel blacklisted for %ds.",
                                ch_name, fails, config.circuit_breaker_cooldown_seconds
                            )
                            add_log(
                                "ERROR",
                                f"Circuit breaker tripped for {ch_name} ({fails} consecutive fails). "
                                f"Blacklisted {config.circuit_breaker_cooldown_seconds}s.",
                                error_msg
                            )
                            controller.close_tab(tab_page)
                            if ch in self._active_tabs:
                                del self._active_tabs[ch]
                            continue

                    elif status == "skipped":
                        logger.warning("Live chat skipped on %s: %s", ch_name, error_msg)
                        stream_info["skip_count"] = stream_info.get("skip_count", 0) + 1
                        err_lower = (error_msg or "").lower()
                        # If skipped twice or chat is disabled/members-only/subscribers-only, eject and blacklist for 30 mins
                        if stream_info["skip_count"] >= 2 or "disabled" in err_lower or "members-only" in err_lower or "subscribers-only" in err_lower:
                            logger.info("Ejecting stream %s after %d skips (%s). Blacklisting 30m to free slot for open chat rooms.", ch_name, stream_info["skip_count"], error_msg)
                            self._session_blacklist[ch] = time.time() + 1800
                            if video_id:
                                self._session_blacklist[video_id] = time.time() + 1800
                            controller.close_tab(tab_page)
                            if ch in self._active_tabs:
                                del self._active_tabs[ch]

                    # Stagger delay before posting to the next concurrent stream
                    self.state = "cooldown"
                    self.activity = f"Cycling {active_count} rooms: sleeping {delay_between_tabs}s before next stream..."
                    self._sleep_with_cancel(delay_between_tabs)
                    self.state = "running"

            except Exception as exc:
                logger.error("Unexpected error in Multi-Tab YouTube loop: %s", exc, exc_info=True)
                add_log("ERROR", "Unexpected error in Multi-Tab loop", str(exc))
                self._sleep_with_cancel(20)

        # Clean up all tabs and browser within this same greenlet thread
        for ch, s in list(self._active_tabs.items()):
            try:
                controller.close_tab(s.get("page"))
            except Exception:
                pass
        self._active_tabs.clear()
        try:
            controller.close()
        except Exception:
            pass

        self.state = "stopped"
        self.activity = "Stopped"
        self.is_running = False
        logger.info("YouTube Multi-Tab Engine cleanly stopped.")

    # ── Safety Helpers ────────────────────────────────────────────────────────

    def _post_with_retry(self, promo_text: str, tab_page, ch_name: str, max_retries: int = 3) -> Dict[str, Any]:
        """
        Posts a message with exponential back-off retry.
        Retry schedule: 10s → 30s → 60s (base * 2^attempt).
        Stops immediately on velocity_warning or velocity guard.
        """
        last_result: Dict[str, Any] = {"status": "failed", "error": "No attempt made"}
        base_wait = config.retry_base_seconds  # default: 10s

        for attempt in range(max_retries):
            if not self.is_running or self._stop_event.is_set():
                return {"status": "failed", "error": "Engine stopped during retry"}
            if time.time() < self._velocity_guard_until:
                return {"status": "failed", "error": "Velocity guard active — skipping retry"}

            last_result = controller.post_live_chat_message(promo_text, page=tab_page, dry_run=config.dry_run)
            status = last_result.get("status", "failed")

            if status in ("success", "velocity_warning", "skipped"):
                return last_result  # No retry on these outcomes

            if attempt < max_retries - 1:
                wait_secs = base_wait * (2 ** attempt)  # 10s, 20s, 40s
                logger.warning(
                    "Post attempt %d/%d failed on %s (%s). Retrying after %ds...",
                    attempt + 1, max_retries, ch_name, status, wait_secs
                )
                self._sleep_with_cancel(wait_secs)

        logger.error("All %d post attempts failed for %s. Last status: %s", max_retries, ch_name, last_result.get("status"))
        return last_result

    def _sleep_with_cancel(self, seconds: float):
        """Interruptible sleep that yields immediately when engine is stopped."""
        self._stop_event.wait(timeout=seconds)


engine = YouTubeEngine()
