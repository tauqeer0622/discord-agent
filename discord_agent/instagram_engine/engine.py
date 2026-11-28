import os
import re
import time
import random
import threading
import urllib.parse
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from .config import config
from .database import (
    add_log, record_comment,
    get_comments_today_count, is_post_commented, is_author_recently_commented,
    save_scanned_post, get_scanned_posts, get_stats
)
from .browser_controller import controller
from .comment_generator import generator


class InstagramEngine:
    """
    Main Autonomous Growth Engine for Instagram (BR Axis / SpikeSignals).
    - Discovers fresh crypto, equities, forex, and technical analysis Reels & Posts.
    - Paces comments with human reading dwells and session batching.
    - Strictly obeys daily comment caps (default 12/day) and 7-day author cooldowns.
    """

    def __init__(self):
        self.state = "stopped"  # "stopped" | "running" | "paused"
        self.activity = "Idle"
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.comments_today = 0
        self.last_action_time: float = 0.0

    def get_status(self) -> Dict[str, Any]:
        """Returns the live operational status of the Instagram engine."""
        self.comments_today = get_comments_today_count()
        return {
            "state": self.state,
            "activity": self.activity,
            "engine_mode": getattr(config, "engine_mode", "comments"),
            "comments_today": self.comments_today,
            "daily_comment_limit": config.daily_comment_limit,
            "target_hashtags": config.target_hashtags,
            "target_creators": config.target_creators,
            "warmup_mode": config.warmup_mode,
            "dry_run": config.dry_run,
            "browser_active": controller.is_alive(),
        }

    def start(self):
        """Starts the background Instagram automation worker thread."""
        if self.state == "running":
            return
        self._stop_event.clear()
        self.state = "running"
        self.activity = "Starting Instagram engine worker..."
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="InstagramEngineWorker")
        self._thread.start()
        add_log("INFO", f"Instagram growth engine started (limit={config.daily_comment_limit}/day, dry_run={config.dry_run}).")

    def stop(self):
        """Gracefully halts the background automation worker."""
        if self.state == "stopped":
            return
        self.activity = "Stopping Instagram engine..."
        self._stop_event.set()
        self.state = "stopped"
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        controller.stop()
        self.activity = "Idle"
        add_log("INFO", "Instagram growth engine stopped.")

    def comment_single_discussion(self, reel_url: str = None, caption: str = None, author: str = None, tag: str = None, comment_text: str = None, dry_run: bool = True) -> dict:
        """Trigger an isolated single comment (useful for dashboard manual test/dry-run)."""
        reel_url = reel_url or "https://www.instagram.com/reel/sample_test/"
        caption = caption or "Technical analysis breakdown on SPY and Bitcoin daily market structure."
        author = author or "tradingview"
        tag = tag or "trading"

        if comment_text and comment_text.strip():
            reply_text = generator._clean_for_instagram(comment_text.strip())
        else:
            reply_text = generator.generate(caption, author, tag)

        res = controller.post_comment_to_discussion(
            post_url=reel_url,
            post_data={
                "url": reel_url,
                "title": caption[:60],
                "caption": caption,
                "author": author,
                "keyword": tag
            },
            comment_text=reply_text,
            dry_run=dry_run
        )
        return res

    def _sleep_with_cancel(self, seconds: float) -> bool:
        """Sleeps in small slices so stopping is immediate."""
        end_time = time.time() + seconds
        while time.time() < end_time:
            if self._stop_event.is_set():
                return False
            time.sleep(min(1.0, max(0.1, end_time - time.time())))
        return True

    def _check_scheduled_rest(self) -> Optional[tuple]:
        """Checks if current time falls within configured rest schedule blocks."""
        if not getattr(config, "rest_schedule_enabled", False):
            return None
        now = datetime.now()
        current_minute = now.hour * 60 + now.minute
        for block in config.rest_blocks:
            try:
                start_str, end_str = block.split("-")
                sh, sm = map(int, start_str.split(":"))
                eh, em = map(int, end_str.split(":"))
                start_min = sh * 60 + sm
                end_min = eh * 60 + em

                is_active = (start_min <= current_minute < end_min) if start_min < end_min else (current_minute >= start_min or current_minute < end_min)
                if is_active:
                    mins_left = (end_min - current_minute) if current_minute < end_min else ((24 * 60 - current_minute) + end_min)
                    return (mins_left * 60, block)
            except Exception:
                continue
        return None

    def _run_loop(self):
        """Main autonomous worker loop for Instagram discussion commenting."""
        cycle_comments = 0

        while not self._stop_event.is_set():
            try:
                # 1. Check Working-Hours Rest Windows
                rest_check = self._check_scheduled_rest()
                if rest_check:
                    secs_to_sleep, block_tag = rest_check
                    h = secs_to_sleep // 3600
                    m = (secs_to_sleep % 3600) // 60
                    self.activity = f"Scheduled rest window ({block_tag}). Resting {h}h {m}m..."
                    add_log("INFO", f"🌙 Scheduled rest window ({block_tag}) active. Instagram engine resting {h}h {m}m.")
                    if not self._sleep_with_cancel(secs_to_sleep):
                        break
                    continue

                # 2. Check Daily Action Quotas
                comments_today = get_comments_today_count()
                if comments_today >= config.daily_comment_limit:
                    now = datetime.now(timezone.utc)
                    secs_to_midnight = ((24 - now.hour - 1) * 3600) + ((60 - now.minute - 1) * 60) + (60 - now.second) + 300
                    h = secs_to_midnight // 3600
                    m = (secs_to_midnight % 3600) // 60
                    self.activity = f"Daily comment quota fulfilled ({comments_today}/{config.daily_comment_limit}). Resting {h}h {m}m."
                    add_log("INFO", f"Daily Instagram comment quota fulfilled. Resting {h}h {m}m until next UTC day.")
                    self._sleep_with_cancel(secs_to_midnight)
                    continue

                # 3. Discover candidates to engage with via Hashtags (primary) with Creator fallback
                hashtags = list(config.target_hashtags)
                random.shuffle(hashtags)
                target_tag = hashtags[0] if hashtags else "codinginterview"

                self.activity = f"Discovering fresh posts under #{target_tag}..."
                posts = []
                try:
                    posts = controller.discover_posts_by_hashtag(target_tag, max_posts=3)
                except Exception as ex_disc:
                    add_log("WARN", f"Hashtag discovery notice for #{target_tag}: {str(ex_disc)[:80]}")

                # Fallback to rotating curated tech creators if hashtag search returned no new candidates
                if not posts and config.target_creators:
                    eligible_creators = [c for c in config.target_creators if not is_author_recently_commented(c, hours=168)]
                    if eligible_creators:
                        creator = random.choice(eligible_creators)
                        self.activity = f"Targeting latest content by @{creator} (#{target_tag})..."
                        posts = [{
                            "post_id": f"creator_{creator}_{int(time.time())}",
                            "url": f"https://www.instagram.com/{creator}/",
                            "author": creator,
                            "caption": f"Coding interview prep by @{creator}",
                            "hashtag": target_tag
                        }]
                    else:
                        add_log("INFO", "All target creators have been engaged within the last 7 days. Engine resting 1h.")
                        self.activity = "All target creators on 7-day cooldown. Resting."
                        self._sleep_with_cancel(3600)
                        continue

                for post in posts:
                    if self._stop_event.is_set():
                        break
                    if get_comments_today_count() >= config.daily_comment_limit:
                        break

                    post_url = post["url"]
                    post_id = post["post_id"]
                    author = post["author"]
                    caption = post["caption"]

                    # Check deduplication & author cooldowns
                    is_profile_seed = ("/reel/" not in post_url and "/p/" not in post_url)
                    if not is_profile_seed and is_post_commented(post_id, post_url):
                        continue
                    if is_author_recently_commented(author, hours=168):
                        continue

                    # Check negative keywords / layoff filter
                    caption_lower = caption.lower()
                    if any(neg in caption_lower for neg in config.negative_keywords):
                        continue

                    reply_text = generator.generate(caption, author, target_tag)
                    self.activity = f"Commenting on Reel by @{author} ({'DRY RUN' if config.dry_run else 'LIVE'})..."

                    res = controller.post_comment_to_discussion(
                        post_url=post_url,
                        post_data=post,
                        comment_text=reply_text,
                        dry_run=config.dry_run
                    )

                    # Circuit breaker check
                    if res.get("error_type") in ("RATE_LIMITED", "SECURITY_CHECKPOINT", "ACTION_BLOCKED"):
                        self.state = "paused"
                        self.activity = f"Circuit Breaker Active: {res.get('message')}. Paused immediately."
                        add_log("ERROR", f"🛑 CIRCUIT BREAKER TRIGGERED: {res.get('message')}. Engine paused.")
                        break

                    if res.get("error_type") == "NOT_LOGGED_IN":
                        self.state = "paused"
                        self.activity = "Authentication required. Please run login_instagram.bat."
                        add_log("ERROR", "🛑 Instagram login required. Engine paused.")
                        break

                    if res.get("success"):
                        cycle_comments += 1
                        self.comments_today = get_comments_today_count()
                        self.last_action_time = time.time()
                        add_log("SUCCESS", f"Instagram comment placed under @{author}'s post! ({self.comments_today}/{config.daily_comment_limit} today)")

                        # Human pacing delay (5 to 10 minutes)
                        delay = random.randint(config.min_delay_seconds, config.max_delay_seconds)
                        self.activity = f"Human pacing cooldown: waiting {delay//60}m {delay%60}s before next comment..."
                        add_log("INFO", f"Human pacing delay: sleeping {delay}s before next Instagram action.")
                        if not self._sleep_with_cancel(delay):
                            break
                    else:
                        # Short pause after a skipped or locked post
                        self._sleep_with_cancel(random.randint(40, 60))

                # Session Batch Rest (After placing 3 comments, rest 45 minutes)
                if cycle_comments >= getattr(config, "session_comments_limit", 3):
                    mins = config.session_cooldown_seconds // 60
                    self.activity = f"Session cooldown: resting {mins}m after {cycle_comments} comments..."
                    add_log("INFO", f"Session cooldown active ({cycle_comments} Instagram comments placed). Resting {mins}m.")
                    cycle_comments = 0
                    if not self._sleep_with_cancel(config.session_cooldown_seconds):
                        break

                # Inter-sweep rest
                sweep_delay = random.randint(180, 300)
                self.activity = f"Resting between discovery cycles ({sweep_delay//60}m)..."
                if not self._sleep_with_cancel(sweep_delay):
                    break

            except Exception as e:
                add_log("ERROR", f"Unhandled error in Instagram loop: {str(e)[:150]}")
                if not self._sleep_with_cancel(60):
                    break

        self.activity = "Idle"
        if self.state != "paused":
            self.state = "stopped"


engine = InstagramEngine()
