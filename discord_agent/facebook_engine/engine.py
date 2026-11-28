import os
import glob
import time
import random
import threading
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from .config import config
from .database import (
    add_log, get_stats, get_posts_today_count,
    get_comments_today_count, has_image_been_posted,
    is_post_commented
)
from .browser_controller import controller
from .comment_generator import generator


class FacebookEngine:
    """
    Autonomous orchestration engine for Facebook discussion engagement (Mirroring X Engine):
    1. Discovers and comments on active financial/trading discussions matching keywords.
    2. Attaches high-value SpikeSignals market infographic cards to comments.
    3. Standalone feed posts are managed manually by the human marketing team (removed from automation).
    4. Enforces strict human-cadence delays, persistent SQLite quotas, and anti-ban circuit breakers.
    """

    def __init__(self):
        self.state: str = "stopped"  # stopped | running | paused
        self.activity: str = "Idle"
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.posts_today: int = get_posts_today_count()
        self.comments_today: int = get_comments_today_count()
        self.last_action_time: Optional[float] = None

    def get_status(self) -> Dict[str, Any]:
        """Returns real-time status of the Facebook automation engine."""
        self.posts_today = get_posts_today_count()
        self.comments_today = get_comments_today_count()
        return {
            "state": self.state,
            "activity": self.activity,
            "posts_today": 0,
            "comments_today": self.comments_today,
            "daily_post_limit": 0,
            "feed_posts_managed_by": "Marketing Team",
            "daily_comment_limit": config.daily_comment_limit,
            "target_groups": config.target_groups,
            "target_keywords": config.target_keywords,
            "engine_mode": "comments",
            "warmup_mode": config.warmup_mode,
            "dry_run": config.dry_run,
            "attach_image": config.attach_image,
            "browser_active": controller.is_alive(),
        }

    def start(self):
        """Starts the background Facebook automation loop."""
        if self.state == "running":
            return
        self._stop_event.clear()
        self.state = "running"
        self.activity = "Starting"
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="FacebookEngineWorker")
        self._thread.start()
        add_log("INFO", "Facebook growth engine worker thread launched.")

    def stop(self):
        """Stops the Facebook automation engine cleanly and shuts down browser."""
        was_running = (self.state == "running")
        self.state = "stopped"
        self.activity = "Stopping"
        self._stop_event.set()
        controller.stop()
        self.activity = "Idle"
        if was_running:
            add_log("INFO", "Facebook growth engine stopped.")

    def _sleep_with_cancel(self, seconds: float) -> bool:
        """Sleeps in small increments, returning False if cancelled."""
        steps = int(seconds * 2)
        for _ in range(steps):
            if self._stop_event.is_set():
                return False
            time.sleep(0.5)
        return True

    def _get_latest_market_card(self, target_group: Optional[str] = None) -> Optional[str]:
        """Finds the most recently generated SpikeSignals infographic card with dimension validation."""
        media_dirs = [
            os.path.abspath(config.media_image_path),
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "x_engine", "media"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "media"),
        ]

        all_cards = []
        for m_dir in media_dirs:
            if os.path.exists(m_dir):
                cards = glob.glob(os.path.join(m_dir, "spikesignals_slot_*.jpg")) + glob.glob(os.path.join(m_dir, "spikesignals_slot_*.png"))
                if not cards:
                    cards = glob.glob(os.path.join(m_dir, "*.jpg")) + glob.glob(os.path.join(m_dir, "*.png"))
                if cards:
                    all_cards.extend(cards)

        if not all_cards:
            return None

        # Filter out corrupt/tiny files (must be >= 25KB and >= 600x400)
        from PIL import Image
        valid_cards = []
        for card in set(all_cards):
            try:
                if os.path.getsize(card) >= 25000:
                    with Image.open(card) as img:
                        if img.width >= 600 and img.height >= 400:
                            valid_cards.append(card)
            except Exception:
                pass

        if not valid_cards:
            return None

        valid_cards.sort(key=os.path.getmtime, reverse=True)

        if target_group:
            for card in valid_cards:
                if not has_image_been_posted(card, target_group):
                    return card

        return valid_cards[0]

    def _format_caption(self) -> str:
        """Constructs an organic, informative market breakdown caption."""
        today_str = datetime.now(timezone.utc).strftime("%b %d, %Y")
        template = random.choice(config.caption_templates) if config.caption_templates else "{prefix} Market Overview • {date}"
        base_caption = template.format(
            prefix=config.caption_prefix,
            date=today_str
        )
        if config.company_cta:
            base_caption += f"\n\n📌 {config.company_cta}"
        return base_caption

    def post_single_group(self, target_group: str, dry_run: Optional[bool] = None) -> Dict[str, Any]:
        """
        Standalone feed posts are disabled in the automation engine.
        Feed posts are handled directly and manually by the marketing team.
        """
        msg = "Feed posting is disabled in the automation engine. Feed posts are managed manually by the marketing team; the engine is dedicated exclusively to discussion comments."
        add_log("INFO", f"ℹ️ {msg}")
        return {"success": False, "message": msg, "disabled": True, "feed_posts_managed_by": "Marketing Team"}

    def comment_single_discussion(
        self,
        target_group: str,
        post_text: str,
        author: str,
        keyword: str,
        dry_run: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Manually triggers a contextual comment under a discussion."""
        is_dry = config.dry_run if dry_run is None else dry_run

        comments_today = get_comments_today_count()
        if comments_today >= config.daily_comment_limit and not is_dry:
            warn = f"Daily comment limit reached ({comments_today}/{config.daily_comment_limit}). Blocked for safety."
            add_log("WARN", f"🛡️ {warn}")
            return {"success": False, "message": warn, "error_type": "DAILY_LIMIT_REACHED"}

        # Attempt to scan for an actual live discussion matching the keyword
        active_target = target_group or "feed"
        scanned = controller.scan_group_discussions(
            target_group=active_target,
            keywords=[keyword] if keyword else config.target_keywords,
            max_results=1
        )

        if scanned:
            target_post = scanned[0]
            real_author = target_post["author"]
            real_text = target_post["content"]
            real_kw = target_post["matched_keyword"]
            add_log("INFO", f"Live discussion matched: '{real_text[:60]}...' by {real_author}")
            comment_text = generator.generate(real_text, real_author, real_kw)
            post_data = target_post
        else:
            comment_text = generator.generate(post_text, author, keyword)
            post_data = {
                "post_id": f"manual_{int(time.time())}",
                "author": author,
                "content": post_text,
                "matched_keyword": keyword,
                "element_index": 0,
                "url": target_group
            }

        card_path = self._get_latest_market_card() if config.attach_image else None

        res = controller.post_comment_to_discussion(
            target_group=target_group,
            post_data=post_data,
            comment_text=comment_text,
            image_path=card_path,
            dry_run=is_dry
        )
        if res.get("success"):
            self.comments_today = get_comments_today_count()
            self.last_action_time = time.time()
        if self.state != "running":
            controller.stop()
        return res

    def _run_loop(self):
        """Main autonomous worker loop: comments on group discussions and publishes daily cards."""
        add_log("INFO", f"Facebook growth engine started (mode={config.engine_mode}). Destinations: {config.target_groups}")

        while not self._stop_event.is_set():
            try:
                # ── PART 1: Autonomous Discussion Commenting (Mirroring X Engine) ──
                if config.engine_mode in ("comments", "hybrid"):
                    comments_today = get_comments_today_count()
                    if comments_today < config.daily_comment_limit:
                        cycle_comments_placed = 0
                        destinations = list(config.target_groups)

                        # If destinations is just ["feed"], dynamically test up to 3 distinct search keywords
                        # per cycle to ensure we actively find open discussions rather than stalling on 1 search
                        search_keywords = list(config.target_keywords)
                        random.shuffle(search_keywords)
                        active_searches = search_keywords[:3] if destinations == ["feed"] else [None]

                        for grp in destinations:
                            if self._stop_event.is_set():
                                break
                            if get_comments_today_count() >= config.daily_comment_limit:
                                break

                            for search_kw in active_searches:
                                if self._stop_event.is_set():
                                    break
                                if get_comments_today_count() >= config.daily_comment_limit:
                                    break

                                scan_target = f"search:{search_kw}" if search_kw else grp
                                kw_list = [search_kw] if search_kw else config.target_keywords
                                self.activity = f"Scanning {grp} for discussions ({search_kw or config.target_keywords[:2]})..."
                                discussions = controller.scan_group_discussions(
                                    target_group=scan_target,
                                    keywords=kw_list,
                                    max_results=3
                                )

                                for post in discussions:
                                    if self._stop_event.is_set():
                                        break
                                    if get_comments_today_count() >= config.daily_comment_limit:
                                        break

                                    p_author = post["author"]
                                    p_text = post["content"]
                                    p_kw = post["matched_keyword"]

                                    self.activity = f"Generating reply for {p_author}..."
                                    reply_text = generator.generate(p_text, p_author, p_kw)

                                    card_path = self._get_latest_market_card() if config.attach_image else None
                                    is_dry = config.dry_run

                                    self.activity = f"Commenting on post by {p_author} ({'DRY RUN' if is_dry else 'LIVE'})..."
                                    res = controller.post_comment_to_discussion(
                                        target_group=grp,
                                        post_data=post,
                                        comment_text=reply_text,
                                        image_path=card_path,
                                        dry_run=is_dry
                                    )

                                    # Circuit breaker check
                                    if res.get("error_type") in ("RATE_LIMITED", "ACCOUNT_BLOCKED") and config.circuit_breaker_enabled:
                                        self.state = "paused"
                                        self.activity = "Circuit Breaker Active: Commenting restricted on Facebook. Paused immediately."
                                        add_log("ERROR", "🛑 CIRCUIT BREAKER TRIGGERED: Commenting restricted. Engine paused.")
                                        break

                                    if res.get("error_type") == "CHECKPOINT_REQUIRED":
                                        self.state = "paused"
                                        self.activity = "Security Checkpoint required. Run login_facebook.bat."
                                        add_log("ERROR", "🛑 Checkpoint required. Engine paused.")
                                        break

                                    if res.get("success"):
                                        cycle_comments_placed += 1
                                        self.comments_today = get_comments_today_count()
                                        self.last_action_time = time.time()
                                        add_log("SUCCESS", f"Facebook comment placed for {p_author}! ({self.comments_today}/{config.daily_comment_limit} today)")

                                        # Pacing delay between comments ONLY on success
                                        delay = random.randint(config.min_delay_seconds, config.max_delay_seconds)
                                        self.activity = f"Cooldown: waiting {delay}s ({delay//60}m) before next discussion"
                                        add_log("INFO", f"Human pacing delay: sleeping {delay}s before next comment.")
                                        if not self._sleep_with_cancel(delay):
                                            break
                                    else:
                                        # Brief pause on skipped/duplicate post — do NOT sleep 4-8 minutes!
                                        self._sleep_with_cancel(random.randint(6, 12))

                                if self.state == "paused":
                                    break
                                # If we placed a comment in this search, advance to next destination
                                if cycle_comments_placed > 0:
                                    break

                            if self.state == "paused":
                                break

                if self.state == "paused":
                    while self.state == "paused" and not self._stop_event.is_set():
                        time.sleep(5)
                    continue

                # ── PART 2: Standalone Market Card Post (REMOVED) ──
                # Feed posts are handled manually by the marketing team.
                # Automation engine strictly focuses on discussion comments.

                # ── PART 3: Quota Rest Cycle (Comments Only) ──
                c_today = get_comments_today_count()
                if c_today >= config.daily_comment_limit:
                    now = datetime.now(timezone.utc)
                    seconds_until_midnight = ((24 - now.hour - 1) * 3600) + ((60 - now.minute - 1) * 60) + (60 - now.second) + 300
                    hrs = seconds_until_midnight // 3600
                    mins = (seconds_until_midnight % 3600) // 60
                    self.activity = f"Daily comment quota fulfilled ({c_today}/{config.daily_comment_limit}). Resting {hrs}h {mins}m until next UTC day."
                    add_log("INFO", f"Facebook daily comment quota fulfilled ({c_today}/{config.daily_comment_limit}). Resting until next UTC day ({hrs}h {mins}m).")
                    self._sleep_with_cancel(seconds_until_midnight)
                    continue

                # Pacing between discovery sweeps:
                # If comments were placed: rest 3-5m. If none placed (e.g. no fresh posts found): rest only 60-90s!
                if cycle_comments_placed > 0:
                    sweep_rest = random.randint(180, 300)
                    self.activity = f"Resting between discussion discovery sweeps ({sweep_rest//60}m)..."
                else:
                    sweep_rest = random.randint(60, 90)
                    self.activity = f"No fresh discussions in cycle. Retrying with new keywords in {sweep_rest}s..."

                if not self._sleep_with_cancel(sweep_rest):
                    break

            except Exception as e:
                add_log("ERROR", f"Unhandled error in Facebook loop: {str(e)[:150]}")
                self.activity = f"Error: {str(e)[:50]}"
                if not self._sleep_with_cancel(60):
                    break

        self.activity = "Idle"
        if self.state != "paused":
            self.state = "stopped"


engine = FacebookEngine()
