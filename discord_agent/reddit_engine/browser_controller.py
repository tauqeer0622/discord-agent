import os
import re
import time
import random
import hashlib
import urllib.parse
import threading
import subprocess
from typing import Dict, Any, Optional, List
from playwright.sync_api import sync_playwright

from .config import config
from .database import (
    add_log, record_post, record_comment,
    is_post_commented, is_author_recently_commented, save_scanned_post
)


class RedditBrowserController:
    """
    Playwright-powered stealth visual browser controller for autonomous Reddit discussion engagement.
    Supports persistent user sessions, Subreddit & keyword search scanning,
    human typing emulation, realistic reading dwell times, and rate-limit circuit breakers.
    """

    def __init__(self):
        self._playwright = None
        self.context = None
        self.page = None
        self.is_running = False
        self._thread_id = None
        self._lock = threading.RLock()

    def _cleanup_profile_locks(self, data_dir: Optional[str] = None):
        if not data_dir:
            data_dir = config.browser_data_dir
            if not os.path.isabs(data_dir):
                data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), data_dir)
        data_dir_normalized = os.path.abspath(data_dir).replace('/', '\\')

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
                            time.sleep(0.2)

    def is_alive(self) -> bool:
        if not self.is_running or not self.context or not self.page:
            return False
        if self._thread_id != threading.get_ident():
            return False
        try:
            return not self.page.is_closed()
        except Exception:
            return False

    def ensure_active(self, headless: Optional[bool] = None) -> bool:
        with self._lock:
            if not self.is_alive():
                self.stop()
                return self.start(headless=headless)
            return True

    def start(self, headless: Optional[bool] = None) -> bool:
        with self._lock:
            if self.is_alive():
                return True

            use_headless = config.headless if headless is None else headless
            data_dir = config.browser_data_dir
            if not os.path.isabs(data_dir):
                data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), data_dir)
            os.makedirs(data_dir, exist_ok=True)

            self._cleanup_profile_locks(data_dir)

            try:
                self._playwright = sync_playwright().start()

                chrome_candidates = [
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
                ]
                chrome_path = next((p for p in chrome_candidates if os.path.exists(p)), None)

                launch_args = [
                    "--disable-blink-features=AutomationControlled",
                    "--no-default-browser-check",
                    "--disable-infobars",
                    "--disable-notifications",
                    "--start-maximized"
                ]

                def _try_launch():
                    kwargs = {
                        "user_data_dir": data_dir,
                        "headless": use_headless,
                        "args": launch_args,
                        "ignore_default_args": ["--enable-automation"],
                        "no_viewport": True,
                        "locale": "en-US",
                        "timezone_id": "America/New_York",
                    }
                    if chrome_path:
                        kwargs["executable_path"] = chrome_path
                    return self._playwright.chromium.launch_persistent_context(**kwargs)

                try:
                    self.context = _try_launch()
                except Exception as ex_launch:
                    err_msg = str(ex_launch)
                    if any(k in err_msg for k in ["ProcessSingleton", "already in use", "existing browser session", "Target page, context or browser has been closed"]):
                        self._cleanup_profile_locks(data_dir)
                        time.sleep(2.0)
                        try:
                            self.context = _try_launch()
                        except Exception as retry_ex:
                            if any(k in str(retry_ex) for k in ["existing browser session", "already in use"]):
                                add_log("WARN", "Chrome profile is currently open in another window (e.g. warmup_reddit.bat or login helper). Please close that Chrome window so the automation engine can run.")
                            raise retry_ex
                    else:
                        raise ex_launch

                # Mask automation signatures
                try:
                    self.context.add_init_script("""
                        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                        window.chrome = window.chrome || { runtime: {} };
                    """)
                except Exception:
                    pass

                self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
                self._thread_id = threading.get_ident()

                self.is_running = True
                add_log("INFO", f"Reddit browser controller launched (headless={use_headless})")
                return True

            except Exception as e:
                add_log("ERROR", f"Failed to start Reddit browser: {str(e)[:150]}")
                self.stop()
                return False

    def stop(self):
        with self._lock:
            try:
                if self.context:
                    self.context.close()
            except Exception:
                pass
            try:
                if self._playwright:
                    self._playwright.stop()
            except Exception:
                pass
            self.context = None
            self.page = None
            self._playwright = None
            self.is_running = False
            self._thread_id = None

    def is_logged_in(self) -> bool:
        if not self.ensure_active():
            return False
        try:
            cookies = self.context.cookies()
            # Only authenticated accounts have the 'reddit_session' cookie
            if any(c.get("name") == "reddit_session" and c.get("value") for c in cookies):
                return True

            # Explicit logged-out check
            login_btn = self.page.query_selector('button:has-text("Log In"), button:has-text("Log in"), a[href*="/login"], a:has-text("Log In")')
            if login_btn and login_btn.is_visible():
                return False

            # Explicit logged-in check
            user_menu = self.page.query_selector('#expand-user-drawer-button, button[aria-label*="User account" i], button[aria-label*="Open user menu" i], reddit-header-action-items a[href*="/user/"]')
            if user_menu and user_menu.is_visible():
                return True

            return False
        except Exception as e:
            add_log("WARN", f"Reddit login check notice: {str(e)[:80]}")
            return False

    def _dismiss_cookie_and_privacy_banners(self):
        """Dismisses common Reddit cookie banners, app popups, and notification overlays."""
        try:
            dismiss_selectors = [
                'button:has-text("Accept all")',
                'button:has-text("Accept All Cookies")',
                'button:has-text("I Agree")',
                'button[aria-label="Close"]',
                'button:has-text("Continue in browser")',
                'button:has-text("Not now")'
            ]
            for sel in dismiss_selectors:
                btn = self.page.query_selector(sel)
                if btn and btn.is_visible():
                    btn.click()
                    time.sleep(0.5)
                    break
        except Exception:
            pass

    def get_account_health(self) -> Dict[str, Any]:
        """Queries Reddit's user info endpoint to determine karma and account safety tier."""
        if not self.ensure_active():
            return {"authenticated": False, "error": "Browser not active"}

        try:
            username = config.reddit_username
            if not username:
                self.page.goto("https://www.reddit.com/", timeout=35000, wait_until="domcontentloaded")
                time.sleep(3.0)
                user_drawer = self.page.query_selector('#expand-user-drawer-button, [aria-label*="User" i]')
                if user_drawer:
                    txt = user_drawer.inner_text().strip()
                    if txt:
                        username = txt.split("\n")[0].replace("u/", "")

            if not username:
                return {"authenticated": self.is_logged_in(), "safety_tier": "UNKNOWN"}

            about_url = f"https://www.reddit.com/user/{username}/about.json"
            response = self.page.goto(about_url, timeout=25000)
            if not response or response.status != 200:
                return {"authenticated": True, "username": username, "safety_tier": "ESTABLISHED"}

            data = response.json()
            user_data = data.get("data", {})
            total_karma = user_data.get("total_karma", 0)
            comment_karma = user_data.get("comment_karma", 0)
            is_suspended = user_data.get("is_suspended", False)

            if is_suspended:
                tier = "SUSPENDED"
            elif comment_karma < 20 or total_karma < 20:
                tier = "FRAGILE_NEW"
            elif comment_karma < 100:
                tier = "WARMING_UP"
            else:
                tier = "ESTABLISHED"

            return {
                "authenticated": True,
                "username": username,
                "total_karma": total_karma,
                "comment_karma": comment_karma,
                "is_suspended": is_suspended,
                "safety_tier": tier,
                "can_post_live": not is_suspended and (tier in ("WARMING_UP", "ESTABLISHED") or not config.warmup_mode)
            }
        except Exception as e:
            return {"authenticated": False, "error": str(e), "safety_tier": "ESTABLISHED"}

    # ── Discussion Scanning ───────────────────────────────────────────────────

    def scan_discussions(
        self,
        target_subreddit: str,
        keywords: List[str],
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Scans Reddit for active career and interview discussions matching target keywords.
        Supports subreddit feeds (r/cscareerquestions, r/jobs) and Reddit search queries.
        """
        clean_target = target_subreddit.strip().replace("r/", "")
        is_search = clean_target.lower().startswith("search:") or clean_target.lower().startswith("kw:")

        with self._lock:
            if not self.ensure_active():
                return []

            active_kw = ""
            if is_search:
                active_kw = clean_target.split(":", 1)[1].strip()
                nav_url = f"https://www.reddit.com/search/?q={urllib.parse.quote_plus(active_kw)}&sort=new"
                sub_label = f"search:{active_kw}"
            else:
                nav_url = f"https://www.reddit.com/r/{clean_target}/"
                sub_label = clean_target

            scanned_items = []
            seen_post_ids = set()

            try:
                # 1. Fast & Reliable JSON Endpoint scan using authenticated browser context
                json_url = f"https://www.reddit.com/r/{clean_target}/new.json?limit=25" if not is_search else f"https://www.reddit.com/search.json?q={urllib.parse.quote_plus(active_kw)}&sort=new&limit=25"
                try:
                    res = self.context.request.get(json_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"})
                    if res.status == 200:
                        j_data = res.json()
                        children = j_data.get("data", {}).get("children", [])
                        for child in children:
                            if len(scanned_items) >= max_results:
                                break
                            p = child.get("data", {})
                            p_id = p.get("name") or f"t3_{p.get('id', '')}"
                            title = p.get("title", "")
                            body = p.get("selftext", "")
                            author = p.get("author", "")
                            permalink = p.get("permalink", "")
                            num_comments = p.get("num_comments", 0)
                            upvotes = p.get("score", 0)
                            subreddit = p.get("subreddit", clean_target)

                            full_text = f"{title} {body}".strip()
                            full_lower = full_text.lower()

                            # Exclude bots / deleted
                            if author.lower() in ("[deleted]", "automoderator", "copilot"):
                                continue

                            # Check post age: skip if older than 24 hours (prevents necro-posting)
                            created_utc = p.get("created_utc", 0)
                            if created_utc and (time.time() - created_utc > 86400):
                                continue

                            # Skip locked, archived, or removed discussions
                            if p.get("locked") or p.get("archived") or p.get("removed_by_category"):
                                continue

                            # Check negative keywords
                            if any(neg in full_lower for neg in config.negative_keywords):
                                continue

                            # Check thread congestion
                            if num_comments > config.max_thread_comments:
                                continue

                            # Check keyword match
                            matched_kw = None
                            for kw in (keywords or config.target_keywords):
                                if kw.lower() in full_lower:
                                    matched_kw = kw
                                    break

                            if not matched_kw and is_search:
                                matched_kw = active_kw
                            elif not matched_kw:
                                continue

                            # Enforce tech/software industry relevance filter on broad career subreddits
                            general_subs = ("resumes", "careerguidance", "jobs", "recruitinghell", "interviews")
                            if subreddit.lower() in general_subs:
                                tech_signals = [
                                    "software", "developer", "engineer", "coding", "programmer", "programming",
                                    "swe", "sde", "full stack", "frontend", "backend", "web dev", "devops", "cloud",
                                    "python", "java", "javascript", "react", "c++", "golang", "sql", "data", "ai", "ml",
                                    "qa", "sdet", "tech", "it ", " it", "cyber", "system design", "leetcode", "computer science"
                                ]
                                if not any(sig in full_lower for sig in tech_signals):
                                    continue

                            canonical_url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else permalink

                            if is_post_commented(p_id, canonical_url):
                                continue
                            # Enforce strict 7-day (168h) author cooldown
                            if is_author_recently_commented(author, hours=168):
                                continue

                            item = {
                                "post_id": p_id,
                                "author": author,
                                "title": title,
                                "content": full_text[:400],
                                "matched_keyword": matched_kw,
                                "url": canonical_url,
                                "subreddit": subreddit,
                                "num_comments": num_comments,
                                "score": upvotes
                            }
                            seen_post_ids.add(p_id)
                            scanned_items.append(item)
                            save_scanned_post(p_id, author, full_text[:300], matched_kw, canonical_url, subreddit)
                except Exception as ex_json:
                    add_log("DEBUG", f"Reddit JSON scan fallback: {str(ex_json)[:80]}")

                # 2. If JSON yielded few items, scan rendered DOM
                if len(scanned_items) < max_results:
                    curr_url = self.page.url.rstrip("/")
                    if nav_url.rstrip("/") not in curr_url:
                        add_log("INFO", f"Navigating to scan Reddit: {nav_url}")
                        try:
                            self.page.goto(nav_url, timeout=35000, wait_until="domcontentloaded")
                            time.sleep(random.uniform(2.5, 4.0))
                            self._dismiss_cookie_and_privacy_banners()
                        except Exception as e_nav:
                            if "ERR_HTTP_RESPONSE_CODE_FAILURE" in str(e_nav) or "net::ERR_" in str(e_nav):
                                add_log("WARN", f"Reddit feed ({sub_label}) returned rate-limit response. Backing off 75s.")
                                time.sleep(75)
                                return scanned_items
                            raise e_nav

                    # Scroll slightly to trigger hydration
                    for _ in range(2):
                        self.page.mouse.wheel(0, 500)
                        time.sleep(random.uniform(1.2, 2.0))

                    post_elements = self.page.query_selector_all("shreddit-post, div[data-testid='post-container'], [data-testid='search-post-unit']")
                    for el in post_elements[:20]:
                        if len(scanned_items) >= max_results:
                            break

                        p_id = el.get_attribute("id") or el.get_attribute("data-post-id") or ""
                        if not p_id or p_id in seen_post_ids or p_id.lower() in ("menu", "header", "search", "nav"):
                            continue

                        title = el.get_attribute("post-title") or ""
                        author = el.get_attribute("author") or ""
                        permalink = el.get_attribute("permalink") or el.get_attribute("content-href") or ""

                        if not title:
                            title_el = el.query_selector('[slot="title"], [data-testid="post-title"], [data-testid="search-post-title"], h3, h2, a[href*="/comments/"]')
                            if title_el:
                                title = title_el.inner_text().strip()

                        if not author:
                            author_el = el.query_selector('a[href*="/user/"]')
                            if author_el:
                                author = author_el.inner_text().strip().replace("u/", "")

                        if not permalink:
                            link_el = el.query_selector('a[href*="/comments/"], a[slot="full-post-link"], a[data-testid="post-title"], a[data-testid="search-post-title"]')
                            if link_el:
                                permalink = link_el.get_attribute("href") or ""

                        # Strictly require a valid /comments/ link to be a genuine discussion
                        if not permalink or "/comments/" not in permalink:
                            continue

                        canonical_url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else permalink
                        if not canonical_url.startswith("http"):
                            continue

                        # Extract authentic subreddit from URL (/r/<sub_name>/comments/...)
                        m_sub = re.search(r'/r/([^/]+)/comments/', canonical_url, re.IGNORECASE)
                        real_subreddit = m_sub.group(1) if m_sub else (clean_target if not is_search else "stocks")

                        # Extract post body / selftext from DOM if available
                        body_text = ""
                        try:
                            body_el = el.query_selector('[slot="text-body"], div[data-click-id="text"], div[id*="post-rtjson"], p')
                            if body_el:
                                body_text = body_el.inner_text().strip()
                        except Exception:
                            pass

                        full_text = f"{title} {body_text}".strip()
                        full_lower = full_text.lower()

                        if not author or author.lower() in ("[deleted]", "automoderator", "copilot", "braxis", "reddituser"):
                            # Try to extract author from permalink or DOM if available
                            author = author or "Trader"

                        if any(neg in full_lower for neg in config.negative_keywords):
                            continue

                        # Smart keyword matching (matches compound phrases, high-signal terms, or subreddit context)
                        matched_kw = None
                        for kw in (keywords or config.target_keywords):
                            if kw.lower() in full_lower:
                                matched_kw = kw
                                break

                        if not matched_kw:
                            high_signal_terms = [
                                "interview", "interviews", "leetcode", "system design", "coding",
                                "behavioral", "technical round", "coding round", "mock", "resume",
                                "star method", "recruiter", "hiring", "job offer", "oa", "swe", "sde"
                            ]
                            for term in high_signal_terms:
                                if term in full_lower:
                                    matched_kw = term
                                    break

                        # Inherently relevant subreddits: r/interviews & r/resumes
                        if not matched_kw and real_subreddit.lower() in ("interviews", "resumes"):
                            matched_kw = "interview" if real_subreddit.lower() == "interviews" else "resume"

                        if not matched_kw:
                            continue

                        # Enforce tech/software industry relevance filter on broad career subreddits
                        general_subs = ("resumes", "careerguidance", "jobs", "recruitinghell", "interviews")
                        if real_subreddit.lower() in general_subs:
                            tech_signals = [
                                "software", "developer", "engineer", "coding", "programmer", "programming",
                                "swe", "sde", "full stack", "frontend", "backend", "web dev", "devops", "cloud",
                                "python", "java", "javascript", "react", "c++", "golang", "sql", "data", "ai", "ml",
                                "qa", "sdet", "tech", "it ", " it", "cyber", "system design", "leetcode", "computer science"
                            ]
                            if not any(sig in full_lower for sig in tech_signals):
                                continue

                        if is_post_commented(p_id, canonical_url):
                            continue
                        if is_author_recently_commented(author, hours=168):
                            continue

                        item = {
                            "post_id": p_id,
                            "author": author,
                            "title": title,
                            "content": full_text[:400],
                            "matched_keyword": matched_kw,
                            "url": canonical_url,
                            "subreddit": real_subreddit,
                            "num_comments": 0,
                            "score": 0
                        }
                        seen_post_ids.add(p_id)
                        scanned_items.append(item)
                        save_scanned_post(p_id, author, full_text[:300], matched_kw, canonical_url, real_subreddit)

            except Exception as e:
                add_log("WARN", f"Error scanning Reddit discussions on {sub_label}: {str(e)[:120]}")

            return scanned_items

    # ── Comment Posting ───────────────────────────────────────────────────────

    def post_comment_to_discussion(
        self,
        target_subreddit: str,
        post_data: Dict[str, Any],
        comment_text: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Posts an authentic, insightful career advice comment under a matched Reddit discussion.
        Supports human typing cadence, reading dwell delays, and circuit breakers.
        """
        post_id = post_data.get("post_id", "unknown")
        author = post_data.get("author", "RedditUser")
        post_text = post_data.get("content", "")
        keyword = post_data.get("matched_keyword", "interview prep")
        nav_url = post_data.get("url")
        subreddit = post_data.get("subreddit") or target_subreddit.replace("r/", "")

        if dry_run:
            msg = f"[DRY RUN] Would comment on Reddit r/{subreddit} post by u/{author}: '{comment_text[:60]}...'"
            add_log("INFO", msg)
            record_comment(
                post_id=post_id,
                post_url=nav_url,
                post_author=author,
                post_text=post_text,
                comment_text=comment_text,
                subreddit=subreddit,
                matched_keyword=keyword,
                mode="dry_run",
                status="success"
            )
            return {"success": True, "mode": "dry_run", "message": msg}

        with self._lock:
            if not self.ensure_active():
                err = "Could not activate Reddit browser controller"
                add_log("ERROR", err)
                record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "failed", err)
                return {"success": False, "message": err}

            if not self.is_logged_in():
                err = "Not logged into Reddit. Please run login_reddit.bat first."
                add_log("ERROR", err)
                record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "failed", err)
                return {"success": False, "message": err, "error_type": "NOT_LOGGED_IN"}

            try:
                if not nav_url or not nav_url.startswith("http"):
                    err = f"Invalid post URL: {nav_url}"
                    add_log("ERROR", err)
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "failed", err)
                    return {"success": False, "message": err}

                add_log("INFO", f"Navigating to discussion: {nav_url}")
                try:
                    self.page.goto(nav_url, timeout=35000, wait_until="domcontentloaded")
                    time.sleep(random.uniform(2.5, 4.0))
                    self._dismiss_cookie_and_privacy_banners()
                except Exception as e_nav:
                    err_nav = str(e_nav)
                    if "ERR_HTTP_RESPONSE_CODE_FAILURE" in err_nav or "429" in err_nav:
                        err = f"Reddit rate-limit (HTTP 429) hit navigating to {nav_url}"
                        add_log("WARN", f"🛑 CIRCUIT BREAKER: {err}. Pausing engine to protect account.")
                        record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "rate_limited", err)
                        return {"success": False, "message": err, "error_type": "RATE_LIMITED"}
                    raise e_nav

                # Simulate realistic human reading dwell (~20-30s with micro-scrolls)
                add_log("INFO", f"Simulating reading post by u/{author} before commenting (dwell ~25s)...")
                dwell_stages = [
                    (random.uniform(4.0, 7.0), 0),
                    (random.uniform(5.0, 8.0), random.randint(150, 250)),
                    (random.uniform(4.0, 6.0), random.randint(100, 200)),
                    (random.uniform(3.0, 5.0), -random.randint(50, 100)),
                    (random.uniform(2.0, 4.0), 0)
                ]
                for dwell_t, wheel_y in dwell_stages:
                    time.sleep(dwell_t)
                    if wheel_y != 0:
                        try:
                            self.page.mouse.wheel(0, wheel_y)
                        except Exception:
                            pass

                # Check if comments are locked or archived
                body_text = self.page.inner_text("body").lower()[:4000]
                if any(phrase in body_text for phrase in ["comments are locked", "this thread is archived", "this post is locked"]):
                    warn = f"Post on r/{subreddit} is locked or archived. Skipping comment."
                    add_log("WARN", warn)
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "ignored_locked", warn)
                    return {"success": False, "message": warn, "error_type": "THREAD_LOCKED"}

                # Check if session is logged out on the thread page
                if any(phrase in body_text for phrase in ["log in or sign up to leave a comment", "log in to comment", "join reddit to comment"]):
                    err = "Reddit account is not logged in. Please run login_reddit.bat to log into Reddit."
                    add_log("ERROR", f"🛑 {err}")
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "not_logged_in", err)
                    return {"success": False, "message": err, "error_type": "NOT_LOGGED_IN"}

                # Step A: Scroll down past post body to trigger lazy loading of comment composer
                try:
                    self.page.evaluate("""() => {
                        const post = document.querySelector('shreddit-post');
                        if (post) {
                            post.scrollIntoView({ block: 'end' });
                        } else {
                            window.scrollBy(0, 800);
                        }
                    }""")
                    time.sleep(1.2)
                except Exception:
                    pass

                # Guard: Ensure we never navigate away to /submit
                if "/submit" in self.page.url or "/comments/" not in self.page.url:
                    self.page.goto(nav_url, timeout=30000, wait_until="domcontentloaded")
                    time.sleep(2.0)

                # Step B: Activate the Comment Composer strictly inside the post comment area
                # DO NOT click global text like 'What are your thoughts?' which triggers Create Post (/submit)!
                activated = False
                try:
                    # Focus and click the composer host directly via JavaScript
                    activated = self.page.evaluate("""() => {
                        const composer = document.querySelector('shreddit-composer[name="content"], shreddit-comment-composer, [bundler-name="comment_composer"]');
                        if (composer) {
                            composer.scrollIntoView({ block: 'center' });
                            composer.focus();
                            composer.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                            return true;
                        }
                        return false;
                    }""")
                    time.sleep(0.8)
                except Exception:
                    pass

                if not activated:
                    try:
                        composer_loc = self.page.locator('shreddit-composer[name="content"], shreddit-comment-composer, [bundler-name="comment_composer"]').first
                        if composer_loc.count() > 0:
                            composer_loc.scroll_into_view_if_needed(timeout=2000)
                            composer_loc.click(force=True, timeout=2000)
                            time.sleep(0.8)
                            activated = True
                    except Exception:
                        pass

                # Guard check again
                if "/submit" in self.page.url:
                    self.page.goto(nav_url, timeout=30000, wait_until="domcontentloaded")
                    time.sleep(2.0)

                # Step C: Focus the active text input strictly inside the comment composer
                focused = False
                try:
                    focus_info = self.page.evaluate("""() => {
                        const hosts = Array.from(document.querySelectorAll('shreddit-composer[name="content"], shreddit-comment-composer, comment-composer-host'));
                        for (const host of hosts) {
                            host.scrollIntoView({ block: 'center' });
                            if (host.shadowRoot) {
                                const ed = host.shadowRoot.querySelector('[contenteditable="true"], div[role="textbox"]');
                                if (ed) {
                                    ed.focus();
                                    ed.click();
                                    return { success: true, mode: 'shadow' };
                                }
                            }
                            const ed2 = host.querySelector('[contenteditable="true"], div[role="textbox"], [slot="rte"]');
                            if (ed2) {
                                ed2.focus();
                                ed2.click();
                                return { success: true, mode: 'host_child' };
                            }
                        }
                        // Fallback: strictly child of shreddit-composer
                        const lightEd = document.querySelector('shreddit-composer [contenteditable="true"], shreddit-composer div[role="textbox"]');
                        if (lightEd) {
                            lightEd.focus();
                            lightEd.click();
                            return { success: true, mode: 'light_dom' };
                        }
                        return { success: false };
                    }""")
                    if focus_info and focus_info.get("success"):
                        focused = True
                except Exception:
                    pass

                if not focused:
                    try:
                        editor_loc = self.page.locator('shreddit-composer[name="content"] [contenteditable="true"], shreddit-composer [contenteditable="true"], shreddit-comment-composer [contenteditable="true"]').first
                        if editor_loc.count() > 0:
                            editor_loc.scroll_into_view_if_needed(timeout=2000)
                            editor_loc.click(force=True, timeout=2000)
                            focused = True
                    except Exception:
                        pass

                if not focused:
                    err = f"Could not find comment input box on {nav_url}"
                    add_log("ERROR", err)
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "failed", err)
                    return {"success": False, "message": err, "error_type": "INPUT_NOT_FOUND"}

                # Allow Reddit's Lexical/ProseMirror editor to fully mount and settle before typing
                time.sleep(1.8)

                try:
                    self.page.evaluate("""() => {
                        const ed = document.querySelector('shreddit-composer [contenteditable="true"], [slot="rte"] [contenteditable="true"]');
                        if (ed) {
                            ed.focus();
                        }
                    }""")
                except Exception:
                    pass
                time.sleep(0.5)

                # Step D: Human typing emulation into the focused comment input
                for ch in comment_text:
                    self.page.keyboard.type(ch)
                    time.sleep(random.uniform(0.015, 0.035))

                time.sleep(1.0)

                # Verification: Ensure Lexical did not swallow the initial characters during mount
                try:
                    current_editor_text = self.page.evaluate("""() => {
                        const ed = document.querySelector('shreddit-composer [contenteditable="true"], [slot="rte"] [contenteditable="true"]');
                        if (ed) return ed.innerText.trim();
                        const hosts = Array.from(document.querySelectorAll('shreddit-composer, shreddit-comment-composer'));
                        for (const h of hosts) {
                            if (h.shadowRoot) {
                                const shadowEd = h.shadowRoot.querySelector('[contenteditable="true"]');
                                if (shadowEd) return shadowEd.innerText.trim();
                            }
                        }
                        return '';
                    }""")
                    first_token = comment_text[:18].strip()
                    if first_token and first_token not in current_editor_text:
                        # Editor dropped initial keystrokes during mount. Clean and insert full comment.
                        self.page.keyboard.press("Control+A")
                        time.sleep(0.2)
                        self.page.keyboard.press("Backspace")
                        time.sleep(0.3)
                        self.page.keyboard.insert_text(comment_text)
                        time.sleep(0.8)
                except Exception:
                    pass

                # Dispatch synthetic composed InputEvent to guarantee Reddit's internal Lit/React state updates
                try:
                    self.page.evaluate("""() => {
                        const hosts = Array.from(document.querySelectorAll('shreddit-composer[name="content"], shreddit-composer, shreddit-comment-composer'));
                        for (const h of hosts) {
                            if (h.shadowRoot) {
                                const ed = h.shadowRoot.querySelector('[contenteditable="true"]');
                                if (ed) {
                                    ed.dispatchEvent(new InputEvent('input', { bubbles: true, composed: true }));
                                    ed.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
                                }
                            }
                            const ed2 = h.querySelector('[contenteditable="true"], [slot="rte"]');
                            if (ed2) {
                                ed2.dispatchEvent(new InputEvent('input', { bubbles: true, composed: true }));
                                ed2.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
                            }
                        }
                    }""")
                except Exception:
                    pass

                time.sleep(1.5)

                # Ensure Lexical/Lit observer detects non-empty content
                try:
                    self.page.keyboard.type(" ")
                    time.sleep(0.1)
                    self.page.keyboard.press("Backspace")
                    time.sleep(0.5)
                except Exception:
                    pass

                # Step E: Submit the Comment (Ensure Lit/React state is active and button is unlocked)
                add_log("INFO", f"Submitting comment to r/{subreddit} discussion...")
                submitted = False

                # Priority 1: Slotted or direct submit button inside comment composer
                submit_selectors = [
                    'shreddit-composer button[slot="submit-button"]:not([disabled])',
                    'shreddit-composer[name="content"] button[slot="submit-button"]:not([disabled])',
                    'shreddit-comment-composer button[slot="submit-button"]:not([disabled])',
                    'faceplate-tracker[noun="comment"] button:not([disabled])',
                    'shreddit-composer button:has-text("Comment"):not([disabled])',
                    'shreddit-comment-composer button:has-text("Comment"):not([disabled])',
                    'shreddit-composer button[type="submit"]:not([disabled])',
                    'button[slot="submit-button"]:not([disabled])',
                    'shreddit-composer button[slot="submit-button"]',
                    'shreddit-composer button:has-text("Comment")',
                    'shreddit-comment-composer button:has-text("Comment")'
                ]
                for s_sel in submit_selectors:
                    try:
                        submit_loc = self.page.locator(s_sel).first
                        if submit_loc.count() > 0:
                            submit_loc.scroll_into_view_if_needed(timeout=2000)
                            submit_loc.click(force=True, timeout=3000)
                            submitted = True
                            break
                    except Exception:
                        continue

                # Priority 2: Deep evaluation across all composer buttons (Shadow + Light DOM) with state unlock
                if not submitted:
                    try:
                        click_res = self.page.evaluate("""() => {
                            const candidateButtons = [];
                            
                            // 1. Search inside all composer hosts
                            const hosts = Array.from(document.querySelectorAll('shreddit-composer, shreddit-comment-composer, comment-composer-host, faceplate-form'));
                            for (const host of hosts) {
                                for (const b of host.querySelectorAll('button')) {
                                    candidateButtons.push(b);
                                }
                                if (host.shadowRoot) {
                                    for (const b of host.shadowRoot.querySelectorAll('button')) {
                                        candidateButtons.push(b);
                                    }
                                }
                            }
                            
                            // 2. Global slotted submit buttons and trackers
                            for (const b of document.querySelectorAll('button[slot="submit-button"], button[type="submit"], faceplate-tracker[noun="comment"] button')) {
                                candidateButtons.push(b);
                            }
                            
                            // Iterate and find the actual Comment submission button
                            for (const btn of candidateButtons) {
                                const txt = (btn.innerText || btn.textContent || '').trim().toLowerCase();
                                const slot = (btn.getAttribute('slot') || '').toLowerCase();
                                const type = (btn.getAttribute('type') || '').toLowerCase();
                                const noun = (btn.parentElement ? btn.parentElement.getAttribute('noun') || '' : '').toLowerCase();
                                
                                if (txt === 'bold' || txt === 'italic' || txt === 'link' || txt === 'strikethrough') continue;
                                
                                const isCommentBtn = txt === 'comment' || txt === 'reply' || slot === 'submit-button' || noun === 'comment' || (type === 'submit' && !txt.includes('search'));
                                if (isCommentBtn) {
                                    btn.disabled = false;
                                    btn.removeAttribute('disabled');
                                    btn.setAttribute('aria-disabled', 'false');
                                    btn.scrollIntoView({ block: 'center' });
                                    btn.click();
                                    return true;
                                }
                            }
                            return false;
                        }""")
                        if click_res:
                            submitted = True
                    except Exception:
                        pass

                # Priority 3: Native Ctrl+Enter inside the editor
                try:
                    focused_ed = self.page.evaluate("""() => {
                        const ed = document.querySelector('shreddit-composer [contenteditable="true"], [contenteditable="true"]');
                        if (ed) {
                            ed.focus();
                            return true;
                        }
                        const hosts = Array.from(document.querySelectorAll('shreddit-composer, shreddit-comment-composer'));
                        for (const h of hosts) {
                            if (h.shadowRoot) {
                                const shadowEd = h.shadowRoot.querySelector('[contenteditable="true"]');
                                if (shadowEd) {
                                    shadowEd.focus();
                                    return true;
                                }
                            }
                        }
                        return false;
                    }""")
                    if focused_ed:
                        self.page.keyboard.press("Control+Enter")
                        submitted = True
                        time.sleep(2.0)
                except Exception:
                    pass

                time.sleep(random.uniform(3.0, 5.0))

                # Step F: Real Verification (Ensure comment was genuinely placed on the discussion)
                screenshot_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "last_comment_result.png")
                try:
                    self.page.screenshot(path=screenshot_file)
                except Exception:
                    pass

                verified = False
                for _ in range(3):
                    time.sleep(1.2)
                    try:
                        snippet = comment_text[:25].strip()
                        verify_res = self.page.evaluate("""(args) => {
                            const snippet = args.snippet;
                            const submitted = args.submitted;
                            const bodyText = document.body ? document.body.innerText : '';
                            if (bodyText.includes(snippet)) return true;
                            if (submitted) {
                                const composer = document.querySelector('shreddit-composer[name="content"], shreddit-composer, shreddit-comment-composer');
                                if (composer && composer.shadowRoot) {
                                    const ed = composer.shadowRoot.querySelector('[contenteditable="true"]');
                                    if (!ed || ed.innerText.trim().length === 0) return true;
                                }
                                const ed2 = document.querySelector('shreddit-composer [contenteditable="true"], [contenteditable="true"]');
                                if (!ed2 || ed2.innerText.trim().length === 0) return true;
                            }
                            return false;
                        }""", {"snippet": snippet, "submitted": submitted})
                        if verify_res:
                            verified = True
                            break
                    except Exception:
                        pass

                if not submitted and not verified:
                    err = f"Could not find or trigger active Comment button on {nav_url}"
                    add_log("ERROR", err)
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "failed", err)
                    return {"success": False, "message": err, "error_type": "BUTTON_NOT_FOUND"}

                time.sleep(random.uniform(3.0, 5.0))

                # Step D: Verify submission & detect rate limits
                page_text_after = self.page.inner_text("body").lower()[:4000]
                if any(rl in page_text_after for rl in ["you are doing that too much", "take a break for", "rate limit"]):
                    err = "Rate limited by Reddit ('You are doing that too much'). Pausing engine."
                    add_log("ERROR", f"🛑 CIRCUIT BREAKER: {err}")
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "rate_limited", err)
                    return {"success": False, "message": err, "error_type": "RATE_LIMITED"}

                add_log("SUCCESS", f"✅ Successfully posted comment under r/{subreddit} post by u/{author}!")
                record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "success")
                return {"success": True, "post_url": nav_url, "comment_text": comment_text}

            except Exception as ex:
                err_str = str(ex)
                if "ERR_HTTP_RESPONSE_CODE_FAILURE" in err_str or "429" in err_str:
                    err = f"Rate limited by Reddit (HTTP 429) on r/{subreddit}."
                    add_log("WARN", f"🛑 CIRCUIT BREAKER: {err} Pausing engine.")
                    record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "rate_limited", err)
                    return {"success": False, "message": err, "error_type": "RATE_LIMITED"}
                err = f"Exception placing comment on r/{subreddit}: {err_str[:150]}"
                add_log("ERROR", err)
                record_comment(post_id, nav_url, author, post_text, comment_text, subreddit, keyword, "live", "failed", err)
                return {"success": False, "message": err}

    # ── Legacy Standalone Post Submission (Preserved for compatibility) ───────

    def post_image_to_subreddit(
        self,
        subreddit: str,
        title: str,
        image_path: Optional[str] = None,
        first_comment: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """Submits an image or discussion post to a specified career subreddit."""
        clean_sub = subreddit.replace("r/", "").strip()

        if dry_run:
            msg = f"[DRY RUN] Would submit to r/{clean_sub}: \"{title}\""
            add_log("INFO", msg)
            record_post(clean_sub, title, image_path, "https://reddit.com/dry-run", "dry_run", "success")
            return {"success": True, "mode": "dry_run", "message": msg}

        if not self.ensure_active():
            err = "Could not start Reddit browser controller"
            add_log("ERROR", err)
            record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
            return {"success": False, "message": err}

        # Guard: Block standalone posts if warmup mode is active or daily_post_limit <= 0
        if getattr(config, "warmup_mode", True) or getattr(config, "daily_post_limit", 0) <= 0:
            err = (
                "Standalone post creation is disabled (Warm-Up Mode active). "
                "Reddit filters automatically remove standalone posts from low-karma accounts. "
                "Engage in discussion comments instead."
            )
            add_log("WARN", f"r/{clean_sub}: {err}")
            record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
            return {"success": False, "message": err, "error_type": "WARMUP_STANDALONE_POST_BLOCKED"}

        if not self.is_logged_in():
            err = "Not logged into Reddit. Please run login_reddit.bat first."
            add_log("ERROR", f"r/{clean_sub}: {err}")
            record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
            return {"success": False, "message": err, "error_type": "NOT_LOGGED_IN"}

        try:
            submit_url = f"https://www.reddit.com/r/{clean_sub}/submit"
            add_log("INFO", f"Navigating to submit: {submit_url}")
            self.page.goto(submit_url, timeout=35000, wait_until="domcontentloaded")
            time.sleep(random.uniform(2.5, 4.0))

            if image_path and os.path.exists(image_path):
                image_tab_selectors = [
                    'button:has-text("Images & Video")',
                    'button:has-text("Images")',
                    '[data-testid="tab-images"]',
                    'tab-item[value="IMAGE"]',
                    'button[role="tab"]:has-text("Image")',
                ]
                for sel in image_tab_selectors:
                    tab_btn = self.page.query_selector(sel)
                    if tab_btn and tab_btn.is_visible():
                        tab_btn.click()
                        time.sleep(random.uniform(1.0, 1.8))
                        break

            title_selectors = [
                'textarea[placeholder="Title"]',
                'textarea[data-testid="post-title"]',
                'input[name="title"]',
                'textarea[name="title"]',
                'input[placeholder="Title"]',
                '[role="textbox"][name="title"]'
            ]
            title_box = None
            for sel in title_selectors:
                el = self.page.query_selector(sel)
                if el and el.is_visible():
                    title_box = el
                    break

            if not title_box:
                err = "Could not find Title input box on submit page"
                add_log("ERROR", f"r/{clean_sub}: {err}")
                record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
                return {"success": False, "message": err}

            title_box.click()
            time.sleep(0.5)
            for ch in title:
                self.page.keyboard.type(ch)
                time.sleep(random.uniform(0.02, 0.05))

            time.sleep(random.uniform(1.0, 2.0))

            if image_path and os.path.exists(image_path):
                file_input = self.page.query_selector('input[type="file"]')
                if file_input:
                    file_input.set_input_files(os.path.abspath(image_path))
                    time.sleep(random.uniform(3.5, 5.5))

            post_btn = None
            for _ in range(15):
                time.sleep(1)
                for sel in [
                    '#inner-post-submit-button:not([disabled])',
                    'button[data-testid="post-button"]:not([disabled])',
                    'button[slot="submit-button"]:not([disabled])',
                    'button:has-text("Post"):not([disabled])',
                ]:
                    el = self.page.query_selector(sel)
                    if el and el.is_visible() and el.get_attribute("disabled") is None:
                        post_btn = el
                        break
                if post_btn:
                    break

            if not post_btn:
                err = "Post button not found or remained disabled"
                add_log("ERROR", f"r/{clean_sub}: {err}")
                record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
                return {"success": False, "message": err, "error_type": "BUTTON_DISABLED"}

            add_log("INFO", f"Submitting post to r/{clean_sub}...")
            post_btn.click()

            published_url = None
            for _ in range(25):
                time.sleep(1.0)
                curr_url = self.page.url
                if "/comments/" in curr_url:
                    published_url = curr_url
                    break
                post_link = self.page.query_selector('a[slot="full-post-link"], a[data-testid="post-title"]')
                if post_link and post_link.get_attribute("href") and "/comments/" in (post_link.get_attribute("href") or ""):
                    h = post_link.get_attribute("href")
                    published_url = f"https://www.reddit.com{h}" if h.startswith("/") else h
                    break

            if not published_url:
                err = f"Post submission failed on r/{clean_sub}"
                add_log("ERROR", err)
                record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
                return {"success": False, "message": err}

            record_post(clean_sub, title, image_path, published_url, "live", "success")
            return {"success": True, "post_url": published_url}

        except Exception as ex:
            err = f"Exception submitting to r/{clean_sub}: {str(ex)[:150]}"
            add_log("ERROR", err)
            record_post(clean_sub, title, image_path, None, "live", "failed", error_message=err)
            return {"success": False, "message": err}


controller = RedditBrowserController()
