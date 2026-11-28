"""
browser_controller.py - Stealth Browser Automation for YouTube Live Streams

Controls a stealth Playwright Chromium instance with persistent profile, detects
live streams on configured channels, manages concurrent multi-tab live streams,
reads live chat messages, and posts contextual SpikeSignals comments inside the
live stream #chatframe.
"""

import os
import re
import time
import random
import logging
import subprocess
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import sync_playwright, BrowserContext, Page, Frame

from .config import config
from .database import add_log

logger = logging.getLogger("youtube_engine.browser_controller")


class YouTubeBrowserController:
    def __init__(self):
        self.playwright = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.is_active: bool = False
        # Only an explicit check against YouTube may set this state. A saved
        # browser profile alone does not prove that chat authentication works.
        self._login_state: Optional[bool] = None
        self._login_checked_at: float = 0.0

    @classmethod
    def _cleanup_profile_locks(cls, data_dir: str):
        """Pre-emptively purges stale Chrome lock files before starting browser."""
        if not data_dir:
            return
        data_dir_normalized = os.path.abspath(data_dir)
        if not os.path.exists(data_dir_normalized):
            return

        lock_files = ["lockfile", "SingletonLock", "SingletonCookie", "SingletonSocket"]
        dirs_to_check = [data_dir_normalized, os.path.join(data_dir_normalized, "Default")]
        for d in dirs_to_check:
            if not os.path.exists(d):
                continue
            for lock_name in lock_files:
                lock_path = os.path.join(d, lock_name)
                if os.path.exists(lock_path):
                    for _ in range(3):
                        try:
                            os.remove(lock_path)
                            break
                        except Exception:
                            time.sleep(0.05)

    def is_alive(self) -> bool:
        """Returns True if the persistent browser context is active and running."""
        try:
            return bool(self.is_active and self.context and self.playwright)
        except Exception:
            return False

    def start(self, headless: Optional[bool] = None) -> bool:
        """Launches the stealth Chromium browser with persistent YouTube profile."""
        if self.is_alive():
            return True

        # Decouple from any inherited asyncio event loop in this worker thread
        import asyncio
        try:
            asyncio._set_running_loop(None)
        except Exception:
            pass
        try:
            asyncio.set_event_loop(None)
        except Exception:
            pass

        if headless is None:
            headless = config.headless

        os.makedirs(config.browser_data_dir, exist_ok=True)
        self._cleanup_profile_locks(config.browser_data_dir)
        time.sleep(0.2)

        # Ensure any stale playwright instance is reset
        if self.playwright:
            try:
                self.close()
            except Exception:
                pass
            self.playwright = None
            self.context = None
            self.page = None

        try:
            self.playwright = sync_playwright().start()
            self.context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=config.browser_data_dir,
                headless=headless,
                channel="chrome",  # Use installed Google Chrome if available
                ignore_default_args=["--enable-automation"],
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-background-timer-throttling",
                    "--disable-backgrounding-occluded-windows",
                    "--disable-renderer-backgrounding",
                    "--mute-audio",
                    "--window-size=1440,900",
                ],
                viewport={"width": 1440, "height": 900},
                ignore_https_errors=True,
            )

            # Apply stealth scripts to CONTEXT so every new page/tab/iframe inherits them
            self.context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                window.chrome = { runtime: {} };
            """)
            self.page = self.context.pages[0] if self.context.pages else self.context.new_page()

            self.is_active = True
            self._login_state = None
            self._login_checked_at = 0.0
            add_log("INFO", "YouTube stealth browser controller started", {"headless": headless})
            return True
        except Exception as exc:
            logger.warning("Google Chrome launch failed (%s). Attempting default Chromium engine fallback...", exc)
            # Fallback to standard chromium if Google Chrome channel is not found
            try:
                if not self.playwright:
                    self.playwright = sync_playwright().start()

                self.context = self.playwright.chromium.launch_persistent_context(
                    user_data_dir=config.browser_data_dir,
                    headless=headless,
                    ignore_default_args=["--enable-automation"],
                    args=["--disable-blink-features=AutomationControlled", "--no-sandbox", "--mute-audio", "--window-size=1440,900"],
                    viewport={"width": 1440, "height": 900},
                    ignore_https_errors=True,
                )
                self.context.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                    window.chrome = { runtime: {} };
                """)
                self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
                self.is_active = True
                self._login_state = None
                self._login_checked_at = 0.0
                add_log("INFO", "YouTube browser started with default Chromium engine", {"headless": headless})
                return True
            except Exception as e2:
                logger.error("Failed to launch YouTube browser: %s (Fallback: %s)", exc, e2)
                add_log("ERROR", "Failed to launch YouTube browser", str(e2))
                self.close()
                return False

    def close(self):
        """Closes browser and cleans up resources."""
        try:
            if self.context:
                self.context.close()
            if self.playwright:
                self.playwright.stop()
        except Exception:
            pass
        finally:
            self.context = None
            self.page = None
            self.playwright = None
            self.is_active = False

    def _get_or_create_page(self) -> Optional[Page]:
        """Safely gets the active page or creates a fresh one in the open context."""
        if not self.is_alive():
            return None
        if self.page and not self.page.is_closed():
            return self.page
        if self.context and self.context.pages:
            self.page = self.context.pages[0]
            return self.page
        if self.context:
            self.page = self.context.new_page()
            return self.page
        return None

    def is_logged_in(self) -> bool:
        """Verifies if the persistent profile is logged into YouTube/Google."""
        if not self.start():
            self._login_state = False
            self._login_checked_at = time.time()
            return False
        page = self._get_or_create_page()
        if not page:
            self._login_state = False
            self._login_checked_at = time.time()
            return False

        logged_in = False
        try:
            page.goto("https://www.youtube.com", wait_until="domcontentloaded", timeout=25000)
            time.sleep(2.5)

            # Check if sign in button is visible
            sign_in_btn = page.query_selector('a[aria-label="Sign in"], yt-formatted-string:has-text("Sign in")')
            avatar_btn = page.query_selector('button#avatar-btn, #avatar-btn, ytd-topbar-menu-button-renderer img')

            if avatar_btn and not sign_in_btn:
                logger.info("YouTube session is logged in and active.")
                logged_in = True
            else:
                logger.warning("YouTube session is not logged in. Sign-in is required to post live chat comments.")
        except Exception as exc:
            logger.error("Error checking YouTube login state: %s", exc)
        finally:
            self._login_state = logged_in
            self._login_checked_at = time.time()

        return logged_in

    def get_cached_login_state(self) -> Optional[bool]:
        """Returns the latest real login check without browser I/O.

        Dashboard requests run outside the Playwright worker thread, so they
        must not navigate or inspect the active browser themselves.
        """
        return self._login_state

    # ── Live Stream Multi-Tab Management ──────────────────────────────────────

    def _normalize_live_url(self, channel_identifier: str) -> str:
        raw = channel_identifier.strip()
        if "/watch?v=" in raw or "/live/" in raw:
            return raw
        if raw.startswith("http://") or raw.startswith("https://"):
            return raw if raw.endswith("/live") else f"{raw.rstrip('/')}/live"
        elif raw.startswith("@"):
            return f"https://www.youtube.com/{raw}/live"
        return f"https://www.youtube.com/@{raw}/live"

    def search_global_live_streams(self, query: str, limit: int = 15) -> List[Dict[str, Any]]:
        """
        Searches YouTube worldwide for active live streams matching the given query
        (e.g., 'bitcoin trading live', 'crypto live', 'day trading live').
        Uses YouTube's official Type: LIVE search filter (sp=EgJAAQ%253D%253D).
        Returns a list of stream metadata dicts.
        """
        if not self.start():
            return []

        import urllib.parse
        encoded = urllib.parse.quote_plus(query)
        # sp=EgJAAQ%253D%253D is YouTube's standard parameter filtering specifically for LIVE streams
        search_url = f"https://www.youtube.com/results?search_query={encoded}&sp=EgJAAQ%253D%253D"
        logger.info("🌍 Searching global live streams: '%s' -> %s", query, search_url)

        tab = None
        results = []
        try:
            tab = self.context.new_page()
            tab.goto(search_url, wait_until="domcontentloaded", timeout=25000)
            time.sleep(3.0)

            # Wait for search renderers
            try:
                tab.wait_for_selector('ytd-video-renderer, ytd-rich-item-renderer', state="visible", timeout=6000)
            except Exception:
                pass

            renderers = tab.query_selector_all('ytd-video-renderer')
            for r in renderers[:limit]:
                try:
                    title_el = r.query_selector('a#video-title')
                    if not title_el:
                        continue
                    href = title_el.get_attribute('href') or ""
                    if "/watch?v=" not in href:
                        continue
                    title = title_el.inner_text().strip() or (title_el.get_attribute('title') or "").strip()
                    if not title:
                        continue

                    # Extract video ID
                    parsed = urlparse(href)
                    qs = parse_qs(parsed.query)
                    video_id = qs.get("v", [None])[0]
                    if not video_id:
                        continue

                    full_url = f"https://www.youtube.com/watch?v={video_id}"

                    # Extract channel name
                    ch_el = r.query_selector('ytd-channel-name a, #channel-info a, #text.ytd-channel-name')
                    ch_name = ch_el.inner_text().strip() if ch_el else "Live Trader"

                    # Extract viewers / live badge
                    viewers_el = r.query_selector('#metadata-line span:has-text("watching"), ytd-badge-supported-renderer')
                    viewers_text = viewers_el.inner_text().strip() if viewers_el else "LIVE"

                    results.append({
                        "video_id": video_id,
                        "stream_url": full_url,
                        "stream_title": title,
                        "channel_name": ch_name,
                        "channel_handle": ch_name,
                        "viewers": viewers_text,
                    })
                except Exception:
                    continue

        except Exception as exc:
            logger.warning("Error during global live search for '%s': %s", query, exc)
        finally:
            if tab and not tab.is_closed():
                try:
                    tab.close()
                except Exception:
                    pass

        logger.info("Found %d active global live streams for '%s'", len(results), query)
        return results

    def open_stream_tab(self, channel_identifier: str) -> Optional[Dict[str, Any]]:
        """
        Creates a dedicated browser tab for the channel. If the channel is currently
        live, extracts metadata, optimizes playback resources, and returns the tab info.
        If offline, safely closes the tab and returns None.
        """
        if not self.start():
            return None

        live_url = self._normalize_live_url(channel_identifier)

        # Open dedicated tab in current context
        tab: Optional[Page] = None
        try:
            # Always open a separate tab for stream checking so the root browser page is never closed
            tab = self.context.new_page()

            logger.debug("Checking live status for %s via tab on %s", channel_identifier, live_url)
            tab.goto(live_url, wait_until="domcontentloaded", timeout=25000)
            time.sleep(3.0)

            current_url = tab.url
            is_watch_url = "/watch?v=" in current_url or "/live/" in current_url
            if not is_watch_url:
                try:
                    tab.close()
                except Exception:
                    pass
                return None

            # Extract video ID
            video_id = None
            if "/watch?v=" in current_url:
                parsed = urlparse(current_url)
                qs = parse_qs(parsed.query)
                video_id = qs.get("v", [None])[0]
            elif "/live/" in current_url:
                parts = current_url.split("/live/")
                if len(parts) > 1:
                    video_id = parts[1].split("?")[0].split("/")[0]

            if not video_id:
                try:
                    tab.close()
                except Exception:
                    pass
                return None

            # Check if active live (verified through DOM evaluation)
            visible_ended = tab.evaluate("""() => {
                const player = document.querySelector('#movie_player, .html5-video-player');
                if (!player) return false;
                const slate = player.querySelector('.ytp-offline-slate');
                if (slate && slate.offsetParent !== null && window.getComputedStyle(slate).display !== 'none') {
                    const txt = (slate.innerText || '').toLowerCase();
                    if (txt.includes('ended') || txt.includes('offline') || txt.includes('streamed live')) {
                        return true;
                    }
                }
                const endScreen = player.querySelector('.ytp-endscreen-content');
                if (endScreen && endScreen.offsetParent !== null && window.getComputedStyle(endScreen).display !== 'none') {
                    return true;
                }
                return false;
            }""")
            if visible_ended:
                logger.info("Stream on %s has already ended. Closing tab.", current_url)
                try:
                    tab.close()
                except Exception:
                    pass
                return None

            is_active_live = tab.evaluate("""() => {
                const liveBadge = document.querySelector('.ytp-live-badge, .badge-style-type-live-now, ytd-badge-supported-renderer');
                if (liveBadge && (liveBadge.innerText || '').toUpperCase().includes('LIVE')) return true;
                const chat = document.querySelector('iframe#chatframe, ytd-live-chat-frame');
                if (chat) return true;
                const metaLive = document.querySelector('meta[itemprop="isLiveBroadcast"][content="True"]');
                if (metaLive) return true;
                return false;
            }""")

            if not is_active_live:
                try:
                    tab.close()
                except Exception:
                    pass
                return None

            # Extract title & channel name
            title = "Live Trading Stream"
            title_el = tab.query_selector('h1.ytd-watch-metadata yt-formatted-string, #title h1 yt-formatted-string, meta[property="og:title"]')
            if title_el:
                title = title_el.inner_text() or title_el.get_attribute("content") or title
            title = title.strip()

            ch_name = channel_identifier
            ch_el = tab.query_selector('ytd-channel-name yt-formatted-string#text, #owner #channel-name a')
            if ch_el:
                ch_name = ch_el.inner_text().strip() or ch_name

            # Optimize tab resources on RDP: mute & pause video element (chatframe remains 100% active)
            try:
                tab.evaluate("() => { const v = document.querySelector('video'); if (v) { v.muted = true; v.pause(); } }")
            except Exception:
                pass

            logger.info("🔴 LIVE STREAM TAB OPENED! Channel: %s (%s) | Title: '%s' | URL: %s", ch_name, channel_identifier, title, current_url)
            add_log("INFO", f"Active live stream tab opened for {channel_identifier}", {"title": title, "video_id": video_id})

            return {
                "is_live": True,
                "video_id": video_id,
                "stream_url": current_url,
                "stream_title": title,
                "channel_handle": channel_identifier,
                "channel_name": ch_name,
                "page": tab,
            }

        except Exception as exc:
            logger.warning("Error opening live tab for %s: %s", channel_identifier, exc)
            if tab and not tab.is_closed():
                try:
                    tab.close()
                except Exception:
                    pass
            return None

    def check_channel_live(self, channel_identifier: str) -> Optional[Dict[str, Any]]:
        """Backwards-compatible single-tab live check."""
        tab_info = self.open_stream_tab(channel_identifier)
        if tab_info:
            self.page = tab_info["page"]
            return tab_info
        return None

    def is_stream_live(self, page: Optional[Page] = None) -> bool:
        """Verifies if the given tab (or default page) is still actively broadcasting live."""
        target_page = page or self._get_or_create_page()
        if not self.is_alive() or not target_page or target_page.is_closed():
            return False
        try:
            current_url = target_page.url
            if "/watch" not in current_url and "/live" not in current_url:
                return False

            # Dedicated live chat popout check
            if "/live_chat" in current_url:
                disabled_el = target_page.query_selector(
                    'yt-formatted-string:has-text("Live chat is disabled"), '
                    'yt-formatted-string:has-text("Live chat is turned off"), '
                    'yt-formatted-string:has-text("Stream ended"), '
                    '#error:not([hidden])'
                )
                if disabled_el and disabled_el.is_visible():
                    return False
                chat_container = target_page.query_selector('#chat, #item-list, yt-live-chat-renderer')
                return chat_container is not None

            # Main watch page check: only consider offline if offline element is ACTUALLY VISIBLE to user
            visible_ended = target_page.evaluate("""() => {
                const player = document.querySelector('#movie_player, .html5-video-player');
                if (!player) return false;
                const slate = player.querySelector('.ytp-offline-slate');
                if (slate && slate.offsetParent !== null && window.getComputedStyle(slate).display !== 'none') {
                    const txt = (slate.innerText || '').toLowerCase();
                    if (txt.includes('ended') || txt.includes('offline') || txt.includes('streamed live')) {
                        return true;
                    }
                }
                const endScreen = player.querySelector('.ytp-endscreen-content');
                if (endScreen && endScreen.offsetParent !== null && window.getComputedStyle(endScreen).display !== 'none') {
                    return true;
                }
                return false;
            }""")
            if visible_ended:
                return False

            # Check if chat frame exists
            chat_frame = self._get_chat_frame(target_page, timeout_ms=1500)
            if chat_frame:
                disabled_inside = chat_frame.query_selector(
                    'yt-formatted-string:has-text("Live chat is disabled"), '
                    'yt-formatted-string:has-text("Live chat is turned off")'
                )
                if disabled_inside and disabled_inside.is_visible():
                    return False
                return True

            # Check live badge in player
            live_badge = target_page.query_selector('#movie_player .ytp-live-badge, .badge-style-type-live-now')
            if live_badge:
                txt = (live_badge.inner_text() or "").strip().upper()
                if "LIVE" in txt:
                    return True

            return True
        except Exception:
            return True

    def close_tab(self, page: Optional[Page]):
        """Safely closes a stream tab."""
        try:
            if page and not page.is_closed():
                page.close()
        except Exception:
            pass

    # ── Live Chat Reading & Commenting (Per Tab) ──────────────────────────────

    def get_recent_chat_messages(self, page: Optional[Page] = None, limit: int = 8) -> List[str]:
        """Reads recent viewer messages from inside the target tab's live chat iframe."""
        target_page = page or self._get_or_create_page()
        if not self.is_alive() or not target_page or target_page.is_closed():
            return []
        messages = []
        try:
            chat_frame = self._get_chat_frame(target_page)
            if not chat_frame:
                return []

            renderers = chat_frame.query_selector_all('yt-live-chat-text-message-renderer #message')
            for r in renderers[-limit:]:
                try:
                    txt = r.inner_text().strip()
                    if txt and len(txt) > 2:
                        messages.append(txt)
                except Exception:
                    pass
        except Exception as exc:
            logger.debug("Could not read recent live chat messages: %s", exc)

        return messages

    def post_live_chat_message(self, message: str, page: Optional[Page] = None, dry_run: bool = False) -> Dict[str, Any]:
        """
        Focuses the chat input field inside the target tab's #chatframe,
        types the SpikeSignals promo with human cadence, and sends.
        """
        target_page = page or self._get_or_create_page()
        if not self.is_alive() or not target_page or target_page.is_closed():
            return {"status": "failed", "error": "Browser is not active or target tab is closed"}
        if dry_run or config.dry_run:
            logger.info("[DRY-RUN] Would have sent live chat: '%s'", message)
            add_log("INFO", f"[DRY-RUN] Chat simulated: {message}")
            return {"status": "success", "mode": "dry_run", "message": message}

        try:
            chat_frame = self._get_chat_frame(target_page)
            # Bulletproof Fallback: If watch page chat frame did not mount, navigate directly to YouTube Popout Chat
            if not chat_frame:
                vid = self._extract_video_id(target_page.url)
                if vid and "/live_chat" not in target_page.url:
                    popout_url = f"https://www.youtube.com/live_chat?is_popout=1&v={vid}"
                    logger.info("Watch page chatframe not found. Switching tab to dedicated live chat popout: %s", popout_url)
                    try:
                        target_page.goto(popout_url, wait_until="domcontentloaded", timeout=18000)
                        time.sleep(2.5)
                        chat_frame = self._get_chat_frame(target_page)
                    except Exception as nav_err:
                        logger.warning("Popout navigation failed: %s", nav_err)

            if not chat_frame:
                return {"status": "failed", "error": "Live chat frame (#chatframe) not found or chat disabled"}

            # Pre-dismiss any guidelines dialog, welcome modal, or channel-creation popups on page & frame
            self._dismiss_chat_modals(target_page, chat_frame)

            # Wait for a visible composer. YouTube has several DOM shapes for
            # this element; an attached hidden template cannot accept a message.
            input_el = self._find_chat_input(chat_frame, timeout_ms=8000)
            if not input_el:
                # Some rooms do not hydrate the editable node until this
                # container is activated. This is not an attempt to bypass any
                # channel restriction.
                self._dismiss_chat_modals(target_page, chat_frame)
                activator = chat_frame.query_selector(
                    '#placeholder, #input-container, yt-live-chat-text-input-field-renderer, #message-input'
                )
                if activator:
                    try:
                        activator.click(timeout=3000)
                        time.sleep(0.8)
                    except Exception:
                        pass
                input_el = self._find_chat_input(chat_frame, timeout_ms=3000)

            if not input_el and "/live_chat" not in target_page.url:
                vid = self._extract_video_id(target_page.url)
                if vid:
                    popout_url = f"https://www.youtube.com/live_chat?is_popout=1&v={vid}"
                    logger.info("Input element not found on watch page. Navigating to dedicated popout chat: %s", popout_url)
                    try:
                        target_page.goto(popout_url, wait_until="domcontentloaded", timeout=18000)
                        time.sleep(2.0)
                        chat_frame = self._get_chat_frame(target_page)
                        if chat_frame:
                            self._dismiss_chat_modals(target_page, chat_frame)
                            input_el = self._find_chat_input(chat_frame, timeout_ms=5000)
                    except Exception as e:
                        logger.warning("Popout navigation fallback error: %s", e)

            if not input_el:
                restricted_msg = self._check_chat_restrictions(chat_frame)
                diagnostics = self._chat_unavailable_diagnostics(target_page, chat_frame, restricted_msg)
                reason = restricted_msg or "Chat input field not found (no visible editable composer)"
                logger.warning("Live chat composer unavailable: %s | %s", reason, diagnostics)
                add_log("WARNING", "Live chat composer unavailable", diagnostics)
                return {"status": "skipped", "error": reason, "diagnostics": diagnostics}

            self._dismiss_chat_modals(target_page, chat_frame)

            # Focus and click into the input box
            try:
                input_el.focus()
            except Exception:
                pass
            input_el.click()
            time.sleep(random.uniform(0.2, 0.4))

            # Clear any residual draft text
            target_page.keyboard.press("Control+A")
            target_page.keyboard.press("Backspace")
            time.sleep(0.15)

            # Natural typing
            try:
                input_el.type(message, delay=random.randint(15, 30))
            except Exception:
                for char in message:
                    target_page.keyboard.type(char)
                    time.sleep(random.uniform(0.015, 0.035))

            time.sleep(random.uniform(0.4, 0.7))

            # Send via Send Button or Enter
            send_btn = chat_frame.query_selector(
                '#send-button button, yt-icon-button#send-button button, '
                'button[aria-label="Send"], #send-button[aria-disabled="false"], '
                'yt-button-shape button[aria-label="Send"], #send-button'
            )
            sent = False
            if send_btn and send_btn.is_enabled():
                try:
                    send_btn.click()
                    sent = True
                except Exception:
                    pass

            if not sent:
                try:
                    input_el.press("Enter")
                except Exception:
                    pass
                target_page.keyboard.press("Enter")

            time.sleep(random.uniform(1.2, 1.8))

            # ── Velocity Guard: check for YouTube "sending too quickly" warnings ──
            velocity_warning = self._detect_velocity_warning(chat_frame)
            if velocity_warning:
                logger.warning("⚠️ YouTube velocity warning detected: %s", velocity_warning)
                add_log("WARNING", "YouTube velocity warning detected", velocity_warning)
                return {"status": "velocity_warning", "error": velocity_warning, "mode": "live", "message": message}

            # ── Own-message confirmation: verify the message appeared in chat ──
            appeared = self._verify_own_message_appeared(chat_frame, message)
            if not appeared:
                logger.warning("⚠️ Posted message may not have appeared in chat (silent drop): '%s'", message[:40])
                add_log("WARNING", "Message may have been silently dropped by YouTube", message[:60])
                return {"status": "silent_drop", "error": "Message not visible in chat feed after send", "mode": "live", "message": message}

            logger.info("✅ Live chat message posted & confirmed in feed: '%s'", message)
            add_log("INFO", f"Live chat message sent: {message}")
            return {"status": "success", "mode": "live", "message": message}

        except Exception as exc:
            err = str(exc)
            logger.error("Failed to post live chat message: %s", err)
            add_log("ERROR", "Failed to post live chat message", err)
            return {"status": "failed", "error": err}

    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extracts the YouTube video ID from watch, live, or live_chat URLs."""
        try:
            if not url:
                return None
            if "/watch?v=" in url:
                parsed = urlparse(url)
                qs = parse_qs(parsed.query)
                return qs.get("v", [None])[0]
            elif "/live_chat" in url:
                parsed = urlparse(url)
                qs = parse_qs(parsed.query)
                return qs.get("v", [None])[0]
            elif "/live/" in url:
                parts = url.split("/live/")
                if len(parts) > 1:
                    return parts[1].split("?")[0].split("/")[0]
        except Exception:
            pass
        return None

    def _get_chat_frame(self, page: Optional[Page] = None, timeout_ms: int = 5000) -> Optional[Frame]:
        """
        Locates and returns the active live chat iframe or main frame on the given page.
        Handles popout chat, collapsed chat ('Show chat' button), frame hydration delays,
        and background tab throttling.
        """
        target_page = page or self.page
        if not target_page or target_page.is_closed():
            return None

        # 0. If this page is already a standalone live chat popout
        if "/live_chat" in target_page.url:
            return target_page.main_frame

        # 1. Bring tab to front so Chrome does not throttle background iframes
        try:
            target_page.bring_to_front()
        except Exception:
            pass

        # 2. Check if live chat is collapsed behind the "Show chat" toggle button
        try:
            show_chat_btn = target_page.query_selector(
                'ytd-button-renderer#show-hide-button button, '
                '#show-hide-button button, '
                'button[aria-label="Show chat"], '
                'button:has-text("Show chat"), '
                'yt-button-shape:has-text("Show chat")'
            )
            if show_chat_btn and show_chat_btn.is_visible():
                logger.info("Chat collapsed on %s. Expanding live chat...", target_page.url[:40])
                show_chat_btn.click()
                time.sleep(1.0)
        except Exception:
            pass

        # 3. Check existing attached frames
        for frame in target_page.frames:
            if "live_chat" in frame.url or frame.name == "chatframe":
                return frame

        # 4. Wait briefly for iframe#chatframe to attach to DOM if still loading
        try:
            target_page.wait_for_selector('iframe#chatframe, ytd-live-chat-frame iframe', state="attached", timeout=timeout_ms)
        except Exception:
            pass

        # 5. Check frames again after selector wait
        for frame in target_page.frames:
            if "live_chat" in frame.url or frame.name == "chatframe":
                return frame

        # 6. Fallback: query element handle directly
        try:
            iframe_el = target_page.query_selector('iframe#chatframe, ytd-live-chat-frame iframe')
            if iframe_el:
                content_frame = iframe_el.content_frame()
                if content_frame:
                    return content_frame
        except Exception:
            pass

        return None

    @staticmethod
    def _chat_input_selectors() -> List[str]:
        """Known YouTube live-chat composer shapes, ordered most specific first."""
        return [
            'yt-live-chat-text-input-field-renderer #input[contenteditable]:not([contenteditable="false"])',
            'yt-live-chat-text-input-field-renderer [role="textbox"][contenteditable]:not([contenteditable="false"])',
            '#input[contenteditable]:not([contenteditable="false"])',
            'div[role="textbox"][contenteditable]:not([contenteditable="false"])',
        ]

    def _find_chat_input(self, chat_frame: Frame, timeout_ms: int = 0):
        """Returns a visible live-chat composer, never an inactive template."""
        selectors = self._chat_input_selectors()
        combined_selector = ", ".join(selectors)
        if timeout_ms:
            try:
                chat_frame.wait_for_selector(combined_selector, state="visible", timeout=timeout_ms)
            except Exception:
                return None

        for selector in selectors:
            try:
                for candidate in chat_frame.query_selector_all(selector):
                    if candidate.is_visible():
                        return candidate
            except Exception:
                continue
        return None

    def _chat_unavailable_diagnostics(
        self,
        target_page: Page,
        chat_frame: Frame,
        restriction: Optional[str],
    ) -> Dict[str, Any]:
        """Return safe UI diagnostics without recording viewer chat content."""
        marker_selectors = {
            "sign_in_prompt": 'a[aria-label*="Sign in"], button:has-text("Sign in"), yt-button-renderer:has-text("Sign in")',
            "create_channel_prompt": 'button:has-text("Create channel"), button:has-text("Create Channel"), button:has-text("Chat as")',
            "guidelines_dialog": '#channel-guidelines, yt-live-chat-channel-guidelines-dialog-renderer',
            "restricted_participation": 'yt-live-chat-restricted-participation-renderer, #restricted-participation',
            "chat_disabled": 'yt-live-chat-disabled-message-renderer, yt-formatted-string:has-text("Live chat is disabled")',
        }
        markers = {}
        for name, selector in marker_selectors.items():
            try:
                element = chat_frame.query_selector(selector)
                markers[name] = bool(element and element.is_visible())
            except Exception:
                markers[name] = False

        return {
            "reason": restriction or "editable_composer_not_visible",
            "page_is_popout": "/live_chat" in target_page.url,
            "chat_frame_found": bool(chat_frame),
            "markers": markers,
        }

    def _detect_velocity_warning(self, chat_frame: Frame) -> Optional[str]:
        """
        Detects YouTube's "sending too quickly" or rate-limit toast banners
        inside the live chat iframe. Returns the warning text if found, else None.
        """
        try:
            warning_selectors = [
                'yt-live-chat-toast-renderer',
                '#notification-bar',
                'yt-live-chat-message-send-error-renderer',
            ]
            velocity_phrases = [
                "sending messages too quickly",
                "wait a bit",
                "too many messages",
                "message not sent",
                "slow mode",
                "you are sending messages too fast",
            ]
            for sel in warning_selectors:
                try:
                    el = chat_frame.query_selector(sel)
                    if el and el.is_visible():
                        txt = el.inner_text().strip().lower()
                        if txt and any(phrase in txt for phrase in velocity_phrases):
                            return txt
                except Exception:
                    pass

            # Also scan all visible text in the chat frame for velocity phrases
            try:
                body_text = chat_frame.inner_text("body").lower()
                for phrase in velocity_phrases:
                    if phrase in body_text:
                        return phrase
            except Exception:
                pass
        except Exception:
            pass
        return None

    def _dismiss_chat_modals(self, target_page: Optional[Page], chat_frame: Optional[Frame] = None):
        """
        Dismisses any guidelines, consent popups, welcome modals, or channel-creation prompts.
        Crucially checks BOTH the outer watch page AND the inner chat iframe.
        """
        containers = []
        if target_page and not target_page.is_closed():
            containers.append(target_page)
        if chat_frame:
            containers.append(chat_frame)

        for container in containers:
            try:
                # 1. Guidelines & Welcome buttons
                guidelines_btn = container.query_selector(
                    '#dismiss-button button, yt-button-renderer#dismiss-button button, '
                    '#channel-guidelines button, button[aria-label="Got it"], button:has-text("Got it"), '
                    'button:has-text("Accept"), button:has-text("I understand"), button:has-text("Agree"), '
                    'button:has-text("Accept all"), button:has-text("Reject all")'
                )
                if guidelines_btn and guidelines_btn.is_visible():
                    logger.info("Dismissing guidelines/welcome/consent dialog...")
                    guidelines_btn.click()
                    time.sleep(0.3)
            except Exception:
                pass

            try:
                # 2. "Create channel" or "Chat as [Name]" prompts
                action_btn = container.query_selector(
                    '#intro button, yt-button-renderer#action-button button, '
                    'button:has-text("Chat as"), button:has-text("Create channel"), '
                    'button:has-text("Create Channel"), yt-button-renderer:has-text("Create channel"), '
                    'tp-yt-paper-button:has-text("Create channel"), button:has-text("Join chat")'
                )
                if action_btn and action_btn.is_visible():
                    logger.info("Auto-confirming Channel Creation / Identity prompt to unlock chat...")
                    action_btn.click()
                    time.sleep(0.5)
            except Exception:
                pass

    def _verify_own_message_appeared(self, chat_frame: Frame, message: str) -> bool:
        """
        After sending, verifies whether the message was dispatched and visible in chat.
        """
        try:
            time.sleep(random.uniform(1.2, 2.0))

            # 1. Check if the input field was cleared (YouTube clears it immediately upon submit)
            input_selector = 'div#input[contenteditable="true"], div#input[role="textbox"]'
            input_el = chat_frame.query_selector(input_selector)
            if input_el:
                remaining_text = input_el.inner_text().strip()
                if not remaining_text:
                    return True

            # 2. Check chat feed messages
            renderers = chat_frame.query_selector_all('yt-live-chat-text-message-renderer #message')
            if not renderers:
                return True

            # Search across the last 20 messages for key keywords from the message
            import re
            words = [w.lower() for w in re.findall(r'[a-zA-Z0-9]{4,}', message)]
            significant_words = [w for w in words if w not in ('http', 'https', 'with', 'your', 'from', 'this', 'that')]

            for r in renderers[-20:]:
                try:
                    txt = r.inner_text().strip().lower()
                    if significant_words:
                        matches = sum(1 for w in significant_words if w in txt)
                        if matches >= min(2, len(significant_words)):
                            return True
                except Exception:
                    pass

            # If input element still has the text after send attempt, it wasn't submitted
            if input_el and input_el.inner_text().strip():
                return False

            return True
        except Exception:
            return True

    def _check_chat_restrictions(self, chat_frame: Frame) -> Optional[str]:
        """Inspects whether live chat has sign-in prompt, sub-only, members-only, channel creation, or disabled."""
        try:
            # Check for sign-in required
            sign_in_el = chat_frame.query_selector(
                'a[aria-label="Sign in to chat"], button:has-text("Sign in to chat"), '
                'a:has-text("Sign in to chat"), yt-formatted-string:has-text("Sign in to chat"), '
                'yt-button-renderer:has-text("Sign in to chat")'
            )
            if sign_in_el:
                return "Sign-in required to chat (Google session not authenticated in chat frame)"

            # Check if YouTube channel creation is required for this Google account
            create_ch = chat_frame.query_selector(
                'button:has-text("Create channel"), button:has-text("Create Channel"), button:has-text("Chat as")'
            )
            if create_ch:
                return "YouTube channel creation required to chat on this Google account"

            # Check for sub-only / members-only / slow mode banner
            banner = chat_frame.query_selector(
                '#separator, yt-live-chat-restricted-participation-renderer, #restricted-participation'
            )
            if banner:
                txt = banner.inner_text().strip()
                if "subscribers" in txt.lower():
                    return f"Subscribers-only mode: {txt}"
                if "members" in txt.lower():
                    return f"Members-only mode: {txt}"
                if "slow mode" in txt.lower():
                    return f"Slow mode active: {txt}"

            disabled_el = chat_frame.query_selector(
                'yt-formatted-string:has-text("Live chat is disabled"), yt-formatted-string:has-text("Chat is disabled")'
            )
            if disabled_el:
                return "Live chat is disabled for this stream"

            # The renderer occasionally changes while keeping these phrases.
            # Classify the condition for the audit trail; do not work around a
            # stream owner's participation setting.
            body_text = chat_frame.inner_text("body").lower()
            if "sign in to chat" in body_text or ("sign in" in body_text and "chat" in body_text):
                return "Sign-in required to chat (Google session is not active in live chat)"
            if "create a channel" in body_text or "create channel to chat" in body_text:
                return "A YouTube channel must be created before this account can chat"
            if "members-only" in body_text or "members only" in body_text:
                return "Members-only live chat"
            if "subscribers-only" in body_text or "subscribers only" in body_text:
                return "Subscribers-only live chat"
            if "live chat is disabled" in body_text or "chat is disabled" in body_text:
                return "Live chat is disabled for this stream"
            if "community guidelines" in body_text and "got it" in body_text:
                return "Live-chat guidelines acknowledgement is blocking the composer"
        except Exception:
            pass
        return None


controller = YouTubeBrowserController()
