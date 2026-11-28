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
    get_comments_today_count, is_post_commented,
    is_author_recently_commented,
    create_reddit_draft, get_pending_reddit_drafts,
    get_pending_reddit_draft_count, get_approved_reddit_drafts,
    get_reddit_draft_by_id, mark_reddit_draft_approved,
    dismiss_reddit_draft, update_reddit_comment_status
)
from .browser_controller import controller
from .comment_generator import generator


RESTRICTED_SUBREDDITS = {
    "wallstreetbets": {"min_karma": 100, "min_days": 30, "rules": "High-traffic subreddit; strict on spam, scams, and low-effort promotional links."},
    "stocks": {"min_karma": 50, "min_days": 14, "rules": "Prefers analytical discussion; strictly forbids spam/referral links."},
    "investing": {"min_karma": 50, "min_days": 14, "rules": "Focus strictly on long-term investing, DD, and macroeconomic discussion."},
    "Daytrading": {"min_karma": 30, "min_days": 7, "rules": "Focus on setups, price action, and risk management."},
    "CryptoCurrency": {"min_karma": 100, "min_days": 30, "rules": "Strict karma gates on coins and links."},
    "options": {"min_karma": 50, "min_days": 14, "rules": "Focus on options strategies, Greeks, and volatility."},
    "Forex": {"min_karma": 30, "min_days": 7, "rules": "Strict on signal groups, telegram links, and scam brokers."}
}


class RedditEngine:
    """
    Autonomous orchestration engine for Reddit trading & financial discussion engagement:
    1. Discovers and comments on active trading, crypto, stocks, and options discussions.
    2. Uses human reading dwell times, strict daily limits, and anti-ban safeguards.
    3. Enforces strict human-cadence delays, persistent SQLite quotas, 24H rest windows, and anti-ban circuit breakers.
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
        """Returns real-time status of the Reddit automation engine."""
        self.posts_today = get_posts_today_count()
        self.comments_today = get_comments_today_count()
        return {
            "state": self.state,
            "activity": self.activity,
            "posts_today": self.posts_today,
            "comments_today": self.comments_today,
            "pending_drafts": get_pending_reddit_draft_count(),
            "daily_post_limit": config.daily_post_limit,
            "daily_comment_limit": config.daily_comment_limit,
            "target_subreddits": config.target_subreddits,
            "target_keywords": config.target_keywords,
            "engine_mode": getattr(config, "engine_mode", "comments"),
            "warmup_mode": config.warmup_mode,
            "dry_run": config.dry_run,
            "require_approval": getattr(config, "reddit_require_approval", True),
            "browser_active": controller.is_alive(),
        }

    def get_pending_drafts(self) -> List[Dict[str, Any]]:
        """Returns all Reddit drafts currently awaiting approval."""
        expiry_hours = getattr(config, "draft_expiry_hours", 8)
        return get_pending_reddit_drafts(expiry_hours=expiry_hours)

    def approve_draft(self, comment_id: int, edited_text: Optional[str] = None) -> Dict[str, Any]:
        """Marks a Reddit draft as approved; background worker will pick it up and post it."""
        draft = get_reddit_draft_by_id(comment_id)
        if not draft:
            return {"success": False, "error": f"Draft #{comment_id} not found."}
        if draft.get("status") != "pending_approval":
            return {"success": False, "error": f"Draft #{comment_id} is '{draft.get('status')}', not pending_approval."}

        ok = mark_reddit_draft_approved(comment_id, edited_text)
        if ok:
            sub = draft.get("subreddit", "reddit")
            author = draft.get("post_author", "user")
            add_log("INFO", f"✅ Reddit draft #{comment_id} for r/{sub} by u/{author} approved! Queued for posting.")
            return {"success": True, "message": f"Draft #{comment_id} approved and queued for posting."}
        return {"success": False, "error": "Failed to mark draft as approved in database."}

    def dismiss_draft(self, comment_id: int) -> Dict[str, Any]:
        """Dismisses a Reddit draft."""
        ok = dismiss_reddit_draft(comment_id)
        if ok:
            add_log("INFO", f"Draft #{comment_id} dismissed by user.")
            return {"success": True, "message": f"Draft #{comment_id} dismissed."}
        return {"success": False, "error": "Draft not found or already processed."}

    def start(self):
        """Starts the background Reddit automation loop."""
        if self.state == "running":
            return
        self._stop_event.clear()
        self.state = "running"
        self.activity = "Starting"
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="RedditEngineWorker")
        self._thread.start()
        add_log("INFO", "Reddit BR Axis growth engine worker launched.")

    def stop(self):
        """Stops the Reddit automation engine cleanly."""
        was_running = (self.state == "running")
        self.state = "stopped"
        self.activity = "Stopping"
        self._stop_event.set()
        controller.stop()
        self.activity = "Idle"
        if was_running:
            add_log("INFO", "Reddit BR Axis growth engine stopped.")

    def _sleep_with_cancel(self, seconds: float) -> bool:
        """Sleeps in small increments, returning False if cancelled."""
        steps = int(seconds * 2)
        for _ in range(steps):
            if self._stop_event.is_set():
                return False
            time.sleep(0.5)
        return True

    def _check_scheduled_rest(self) -> Optional[tuple]:
        """
        Evaluates configured 24H scheduled rest windows (e.g. 8H rest in two 4H blocks).
        Returns (seconds_to_sleep, block_label) if resting, else None.
        """
        if not getattr(config, "rest_schedule_enabled", False):
            return None
        now = datetime.now()
        curr_min = now.hour * 60 + now.minute
        for b in getattr(config, "rest_blocks", []):
            try:
                s_str, e_str = b.split("-")
                sh, sm = map(int, s_str.split(":"))
                eh, em = map(int, e_str.split(":"))
                s_min = sh * 60 + sm
                e_min = eh * 60 + em
                if s_min <= curr_min < e_min:
                    mins_left = e_min - curr_min
                    secs = mins_left * 60 - now.second + random.randint(15, 60)
                    return (max(60, secs), b)
                elif s_min > e_min:
                    if curr_min >= s_min or curr_min < e_min:
                        mins_left = (1440 - curr_min) + e_min if curr_min >= s_min else e_min - curr_min
                        secs = mins_left * 60 - now.second + random.randint(15, 60)
                        return (max(60, secs), b)
            except Exception:
                pass
        return None

    def comment_single_discussion(
        self,
        target_subreddit: str,
        post_text: str,
        author: str,
        keyword: str,
        dry_run: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Manually triggers a contextual comment under a Reddit discussion."""
        is_dry = config.dry_run if dry_run is None else dry_run
        sub_clean = target_subreddit.replace("r/", "").strip() if target_subreddit else "stocks"

        comments_today = get_comments_today_count()
        if comments_today >= config.daily_comment_limit and not is_dry:
            warn = f"Daily comment limit reached ({comments_today}/{config.daily_comment_limit}). Blocked for safety."
            add_log("WARN", f"🛡️ {warn}")
            return {"success": False, "message": warn, "error_type": "DAILY_LIMIT_REACHED"}

        scanned = []
        if not is_dry:
            scanned = controller.scan_discussions(
                target_subreddit=sub_clean,
                keywords=[keyword] if keyword else config.target_keywords,
                max_results=1
            )

        if scanned:
            target_post = scanned[0]
            real_author = target_post["author"]
            real_text = target_post["content"]
            real_kw = target_post["matched_keyword"]
            add_log("INFO", f"Live Reddit discussion matched: '{real_text[:60]}...' by u/{real_author}")
            comment_text = generator.generate(real_text, real_author, real_kw)
            post_data = target_post
        elif is_dry:
            comment_text = generator.generate(post_text, author, keyword)
            post_data = {
                "post_id": f"t3_manual_{int(time.time())}",
                "author": author,
                "content": post_text,
                "matched_keyword": keyword,
                "url": f"https://www.reddit.com/r/{sub_clean}/comments/test_post",
                "subreddit": sub_clean
            }
        else:
            msg = f"No suitable discussion matched keyword filters on r/{sub_clean}. Comment skipped."
            add_log("WARN", f"⚠️ {msg}")
            if self.state != "running":
                controller.stop()
            return {"success": False, "message": msg, "error_type": "NO_MATCHING_POSTS"}

        res = controller.post_comment_to_discussion(
            target_subreddit=sub_clean,
            post_data=post_data,
            comment_text=comment_text,
            dry_run=is_dry
        )
        if res.get("success"):
            self.comments_today = get_comments_today_count()
            self.last_action_time = time.time()
        if self.state != "running":
            controller.stop()
        return res

    def post_single_subreddit(self, target_subreddit: str = "stocks", dry_run: Optional[bool] = None) -> Dict[str, Any]:
        """Backward-compatible adapter for /api/reddit/post-now: triggers a discussion comment in target subreddit."""
        return self.comment_single_discussion(
            target_subreddit=target_subreddit,
            post_text="Market structure analysis and key support levels for trading today.",
            author="trader",
            keyword="trading",
            dry_run=dry_run
        )

    def _run_loop(self):
        """Main autonomous worker loop: comments on subreddit & search discussions."""
        add_log("INFO", f"Reddit BR Axis growth engine started (mode={getattr(config, 'engine_mode', 'comments')}). Subreddits: {config.target_subreddits}")

        while not self._stop_event.is_set():
            try:
                # 1. 24H Scheduled Rest Windows (e.g. two 4H blocks = 8H total rest)
                rest_check = self._check_scheduled_rest()
                if rest_check:
                    secs_to_sleep, block_tag = rest_check
                    h_sleep = secs_to_sleep // 3600
                    m_sleep = (secs_to_sleep % 3600) // 60
                    self.activity = f"Scheduled rest window ({block_tag}). Resting {h_sleep}h {m_sleep}m..."
                    add_log("INFO", f"🌙 Scheduled 4H rest window ({block_tag}) active. Reddit engine resting {h_sleep}h {m_sleep}m.")
                    if not self._sleep_with_cancel(secs_to_sleep):
                        break
                    continue

                # 2. Check for User-Approved Drafts (Priority Worker)
                approved_drafts = get_approved_reddit_drafts()
                if approved_drafts:
                    for draft in approved_drafts:
                        if self._stop_event.is_set() or self.state != "running":
                            break
                        draft_id = draft["id"]
                        p_sub = draft.get("subreddit", "stocks")
                        p_author = draft.get("post_author", "user")
                        p_text = draft.get("post_text", "")
                        p_url = draft.get("post_url", "")
                        p_id = draft.get("post_id", "")
                        c_text = draft.get("comment_text", "")

                        self.activity = f"Posting approved draft #{draft_id} to r/{p_sub} for u/{p_author}..."
                        add_log("INFO", f"🚀 Executing approved Reddit draft #{draft_id} for r/{p_sub}...")

                        post_dict = {
                            "post_id": p_id,
                            "url": p_url,
                            "author": p_author,
                            "content": p_text,
                            "subreddit": p_sub
                        }

                        res = controller.post_comment_to_discussion(
                            target_subreddit=p_sub,
                            post_data=post_dict,
                            comment_text=c_text,
                            dry_run=config.dry_run
                        )

                        if res.get("success"):
                            update_reddit_comment_status(draft_id, "success", post_url=res.get("comment_url"))
                            self.comments_today = get_comments_today_count()
                            self.last_action_time = time.time()
                            add_log("SUCCESS", f"✅ Successfully posted approved Reddit comment #{draft_id} to r/{p_sub}!")
                        else:
                            err_msg = res.get("message", "Failed to post comment")
                            update_reddit_comment_status(draft_id, "failed", error_message=err_msg)
                            add_log("WARN", f"❌ Failed to post approved Reddit comment #{draft_id}: {err_msg}")

                        # Human pacing delay after live posting
                        delay = random.randint(config.min_delay_seconds, config.max_delay_seconds)
                        self.activity = f"Pacing cooldown: waiting {delay//60}m {delay%60}s before next Reddit action..."
                        if not self._sleep_with_cancel(delay):
                            break
                    continue

                comments_today = get_comments_today_count()
                if comments_today < config.daily_comment_limit:
                    cycle_comments_placed = 0

                    # Rotate through target trading subreddits directly (avoids aggressive /search/ 429 limits)
                    sub_pool = list(config.target_subreddits)
                    random.shuffle(sub_pool)
                    destinations = sub_pool[:5]

                    for dest in destinations:
                        if self._stop_event.is_set():
                            break
                        if get_comments_today_count() >= config.daily_comment_limit:
                            break

                        self.activity = f"Scanning {dest} for trading & market discussions..."
                        discussions = controller.scan_discussions(
                            target_subreddit=dest,
                            keywords=config.target_keywords,
                            max_results=3
                        )

                        seen_authors_in_cycle = set()
                        for post in discussions:
                            if self._stop_event.is_set():
                                break
                            if get_comments_today_count() >= config.daily_comment_limit:
                                break

                            p_author = post["author"]
                            p_text = post["content"]
                            p_kw = post["matched_keyword"]
                            p_sub = post["subreddit"]

                            # Deduplicate authors within the same cycle
                            clean_author = (p_author or "").strip().lower()
                            if clean_author in seen_authors_in_cycle:
                                continue
                            seen_authors_in_cycle.add(clean_author)

                            # Organic reading simulation: read 20% without replying
                            if random.random() < 0.20:
                                dwell_pause = random.randint(15, 25)
                                self.activity = f"Simulating reading post by u/{p_author} ({dwell_pause}s)..."
                                self._sleep_with_cancel(dwell_pause)
                                continue

                            self.activity = f"Generating reply for u/{p_author} on r/{p_sub}..."
                            reply_text = generator.generate(p_text, p_author, p_kw)

                            # Human-in-the-Loop Review Queue (100% Anti-Spam Safeguard)
                            require_approval = getattr(config, "reddit_require_approval", False)
                            if require_approval:
                                pending_count = get_pending_reddit_draft_count()
                                queue_limit = getattr(config, "draft_queue_limit", 10)
                                if pending_count >= queue_limit:
                                    self.activity = f"Reddit draft queue full ({pending_count} pending). Waiting for human review..."
                                    self._sleep_with_cancel(45)
                                    break

                                draft_id = create_reddit_draft(
                                    post_id=post.get("post_id", ""),
                                    post_url=post.get("url", ""),
                                    post_author=p_author,
                                    post_text=p_text,
                                    comment_text=reply_text,
                                    subreddit=p_sub,
                                    matched_keyword=p_kw
                                )
                                add_log("INFO", f"📝 Created Reddit draft #{draft_id} for r/{p_sub} by u/{p_author} (Awaiting approval)")
                                self.activity = f"Queued draft #{draft_id} for r/{p_sub} (Awaiting approval)"
                                self._sleep_with_cancel(random.randint(6, 12))
                                continue

                            is_dry = config.dry_run
                            self.activity = f"Commenting on r/{p_sub} post by u/{p_author} ({'DRY RUN' if is_dry else 'LIVE'})..."
                            res = controller.post_comment_to_discussion(
                                target_subreddit=p_sub,
                                post_data=post,
                                comment_text=reply_text,
                                dry_run=is_dry
                            )

                            # Circuit breaker check
                            if res.get("error_type") in ("RATE_LIMITED", "ACCOUNT_SUSPENDED") and config.circuit_breaker_enabled:
                                self.state = "paused"
                                self.activity = f"Circuit Breaker Active: {res.get('message', 'Rate limited on Reddit')}. Paused immediately."
                                add_log("ERROR", f"🛑 CIRCUIT BREAKER TRIGGERED: {res.get('message')}. Engine paused.")
                                break

                            if res.get("error_type") == "NOT_LOGGED_IN":
                                self.state = "paused"
                                self.activity = "Authentication required. Please run login_reddit.bat."
                                add_log("ERROR", "🛑 Reddit login required. Engine paused.")
                                break

                            if res.get("success"):
                                cycle_comments_placed += 1
                                self.comments_today = get_comments_today_count()
                                self.last_action_time = time.time()
                                add_log("SUCCESS", f"Reddit comment placed on r/{p_sub} for u/{p_author}! ({self.comments_today}/{config.daily_comment_limit} today)")

                                # Pacing delay between comments
                                delay = random.randint(config.min_delay_seconds, config.max_delay_seconds)
                                self.activity = f"Cooldown: waiting {delay}s ({delay//60}m) before next discussion"
                                add_log("INFO", f"Human pacing delay: sleeping {delay}s before next Reddit comment.")
                                if not self._sleep_with_cancel(delay):
                                    break
                            else:
                                err_type = res.get("error_type", "")
                                if err_type == "RATE_LIMITED":
                                    add_log("WARN", "⚠️ Reddit rate limit hit. Pausing worker for 120s.")
                                    self._sleep_with_cancel(120)
                                else:
                                    # Safe pacing pause after a skipped/failed post to prevent flooding
                                    add_log("INFO", "Pacing pause: waiting 45s before checking next candidate discussion.")
                                    self._sleep_with_cancel(random.randint(40, 60))

                        # Safe pacing delay between scanning different subreddits (prevents HTTP 429)
                        if not self._sleep_with_cancel(random.randint(15, 25)):
                            break

                        if self.state == "paused":
                            break
                        if cycle_comments_placed > 0:
                            break

                    if self.state == "paused":
                        while self.state == "paused" and not self._stop_event.is_set():
                            time.sleep(5)
                        continue

                # Quota rest cycle
                c_today = get_comments_today_count()
                if c_today >= config.daily_comment_limit:
                    now = datetime.now(timezone.utc)
                    seconds_until_midnight = ((24 - now.hour - 1) * 3600) + ((60 - now.minute - 1) * 60) + (60 - now.second) + 300
                    hrs = seconds_until_midnight // 3600
                    mins = (seconds_until_midnight % 3600) // 60
                    self.activity = f"Daily comment quota fulfilled ({c_today}/{config.daily_comment_limit}). Resting {hrs}h {mins}m until next UTC day."
                    add_log("INFO", f"Daily Reddit comment quota fulfilled. Resting {hrs}h {mins}m.")
                    self._sleep_with_cancel(seconds_until_midnight)
                    continue

                # Session Batch Rest (After placing e.g. 4 comments, rest for ~35m)
                if cycle_comments_placed >= getattr(config, "session_comments_limit", 4):
                    session_cooldown = random.randint(config.session_cooldown_seconds, config.session_cooldown_seconds + 300)
                    mins = session_cooldown // 60
                    self.activity = f"Session break: resting {mins}m after {cycle_comments_placed} comments..."
                    add_log("INFO", f"Human session rest active ({cycle_comments_placed} Reddit comments placed). Sleeping {mins} mins.")
                    cycle_comments_placed = 0
                    if not self._sleep_with_cancel(session_cooldown):
                        break

                # Rest between discovery sweeps
                if cycle_comments_placed > 0:
                    sweep_rest = random.randint(180, 300)
                    self.activity = f"Resting between discussion discovery sweeps ({sweep_rest//60}m)..."
                else:
                    sweep_rest = random.randint(60, 90)
                    self.activity = f"No fresh discussions in cycle. Retrying in {sweep_rest}s..."

                if not self._sleep_with_cancel(sweep_rest):
                    break

            except Exception as e:
                add_log("ERROR", f"Unhandled error in Reddit loop: {str(e)[:150]}")
                self.activity = f"Error: {str(e)[:50]}"
                if not self._sleep_with_cancel(60):
                    break

        self.activity = "Idle"
        if self.state != "paused":
            self.state = "stopped"


engine = RedditEngine()
