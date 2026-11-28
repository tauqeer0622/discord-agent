import os
import re
import time
import random
import urllib.parse
import threading
import subprocess
from typing import Dict, Any, Optional, List
from playwright.sync_api import sync_playwright

from .config import config
from .database import (
    add_log, record_comment,
    is_post_commented, is_author_recently_commented, save_scanned_post,
    get_comments_today_count
)
from .comment_generator import generator


class InstagramBrowserController:
    """
    Playwright Browser Controller for Instagram Automation (BR Axis / SpikeSignals).
    Uses a persistent browser profile (cookies, localStorage, session) located in:
      ./instagram_engine/browser_data
    Features:
    - Human reading dwell emulation (20-45s) before commenting.
    - Automatic dismissal of Instagram dialogs ('Save Login Info', 'Turn on Notifications').
    - Strict circuit-breaker on rate limits ('Try again later', 'Action Blocked').
    - Anti-ban pacing and 100% link-free comment delivery.
    """

    def __init__(self):
        self.playwright = None
        self.context = None
        self.page = None
        self._lock = threading.RLock()
        self._headless: bool = config.headless

    def _cleanup_profile_locks(self, data_dir: Optional[str] = None):
        """Cleans up Chrome Singleton lockfiles if a prior session crashed."""
        dir_to_check = data_dir or config.browser_data_dir
        if not os.path.exists(dir_to_check):
            return
        lock_names = ["SingletonLock", "SingletonCookie", "SingletonSocket", "LOCK"]
        for root, dirs, files in os.walk(dir_to_check):
            for f in files:
                if f in lock_names or f.endswith(".lock"):
                    f_path = os.path.join(root, f)
                    try:
                        os.remove(f_path)
                    except Exception:
                        pass
            break

    def is_alive(self) -> bool:
        """Checks if the browser and page are still active and responding."""
        with self._lock:
            try:
                return bool(self.page and not self.page.is_closed() and self.context)
            except Exception:
                return False

    def ensure_active(self, headless: Optional[bool] = None) -> bool:
        """Ensures the browser is started; launches if stopped."""
        with self._lock:
            if not self.is_alive():
                return self.start(headless=headless)
            return True

    def start(self, headless: Optional[bool] = None) -> bool:
        """Starts Playwright with persistent Chrome profile for Instagram."""
        with self._lock:
            if self.is_alive():
                return True

            use_headless = self._headless if headless is None else headless
            os.makedirs(config.browser_data_dir, exist_ok=True)
            self._cleanup_profile_locks(config.browser_data_dir)

            try:
                self.playwright = sync_playwright().start()

                chrome_args = [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-notifications",
                    "--disable-popup-blocking",
                ]

                chrome_candidates = [
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
                ]
                chrome_path = next((p for p in chrome_candidates if os.path.exists(p)), None)

                def _try_launch():
                    kwargs = {
                        "user_data_dir": config.browser_data_dir,
                        "headless": use_headless,
                        "args": chrome_args,
                        "viewport": {"width": 1280, "height": 840},
                        "locale": "en-US",
                        "timezone_id": "Asia/Kolkata",
                        "ignore_default_args": ["--enable-automation"],
                        "timeout": 45000,
                    }
                    if chrome_path:
                        kwargs["executable_path"] = chrome_path
                    else:
                        kwargs["channel"] = "chrome"
                    return self.playwright.chromium.launch_persistent_context(**kwargs)

                try:
                    self.context = _try_launch()
                except Exception as ex_launch:
                    if "ProcessSingleton" in str(ex_launch) or "SingletonLock" in str(ex_launch):
                        self._cleanup_profile_locks(config.browser_data_dir)
                        time.sleep(1.5)
                        self.context = _try_launch()
                    else:
                        raise ex_launch

                self.page = self.context.pages[0] if self.context.pages else self.context.new_page()

                # Stealth overrides
                self.page.add_init_script("""
                    try {
                        const proto = Object.getPrototypeOf(navigator);
                        if ('webdriver' in proto) {
                            delete proto.webdriver;
                        }
                    } catch(e) {}
                """)

                add_log("INFO", f"Instagram browser launched (headless={use_headless}).")
                return True

            except Exception as e:
                add_log("ERROR", f"Failed to start Instagram browser: {str(e)[:150]}")
                self.stop()
                return False

    def stop(self):
        """Cleanly stops the browser and saves session data."""
        with self._lock:
            try:
                if self.page and not self.page.is_closed():
                    self.page.close()
            except Exception:
                pass
            try:
                if self.context:
                    self.context.close()
            except Exception:
                pass
            try:
                if self.playwright:
                    self.playwright.stop()
            except Exception:
                pass
            self.page = None
            self.context = None
            self.playwright = None
            add_log("INFO", "Instagram browser stopped.")

    def is_logged_in(self) -> bool:
        """Verifies if the current Instagram session is logged in."""
        if not self.ensure_active():
            return False
        try:
            curr_url = (self.page.url or "").lower()
            # If redirected to a login, checkpoint, or recaptcha challenge, session is not valid
            if any(term in curr_url for term in ["accounts/login", "checkpoint", "auth_platform", "recaptcha", "challenge"]):
                return False

            # Check for Instagram logged-in navigation cues
            nav_indicators = [
                'svg[aria-label="Home"]',
                'svg[aria-label="Search"]',
                'svg[aria-label="Messages"]',
                'svg[aria-label="Explore"]',
                'svg[aria-label="Reels"]',
                'a[href*="/direct/inbox/"]',
                'span:has-text("Search")',
                'span:has-text("Messages")'
            ]
            for sel in nav_indicators:
                el = self.page.query_selector(sel)
                if el and el.is_visible():
                    return True

            # If login input fields are visible, user is logged out
            user_input = self.page.query_selector('input[name="username"], input[name="password"]')
            if user_input and user_input.is_visible():
                return False

            # Primary check: 'sessionid' or 'ds_user_id' is Instagram's authenticated session cookie
            cookies = self.context.cookies()
            has_session = any(c.get("name") in ("sessionid", "ds_user_id") and c.get("value") for c in cookies)
            if has_session:
                return True

            return False
        except Exception:
            return False

    def _dismiss_popups(self):
        """Dismisses recurring Instagram web dialogs ('Save Login Info', 'Turn on Notifications')."""
        try:
            not_now_selectors = [
                'button:has-text("Not Now")',
                'button:has-text("Not now")',
                'div[role="button"]:has-text("Not Now")',
                'div[role="button"]:has-text("Not now")',
                'button:has-text("Cancel")',
                'button:has-text("Decline optional cookies")',
                'button:has-text("Allow essential cookies only")'
            ]
            for sel in not_now_selectors:
                btn = self.page.query_selector(sel)
                if btn and btn.is_visible():
                    btn.click()
                    time.sleep(0.8)
        except Exception:
            pass

    def check_for_checkpoint(self) -> Optional[str]:
        """Detects if Instagram triggered a security challenge or action block."""
        try:
            url = self.page.url.lower()
            if any(term in url for term in ["checkpoint", "challenge", "suspended", "auth_platform", "recaptcha"]):
                return "Instagram account verification challenge (reCAPTCHA/Checkpoint) detected."

            body_text = self.page.inner_text("body").lower()[:3000]
            if "help us confirm that you own this account" in body_text:
                return "Account ownership verification challenge detected."
            if "we noticed unusual activity" in body_text:
                return "Unusual activity checkpoint triggered."
            if "action blocked" in body_text or "try again later" in body_text:
                return "Action Blocked / Rate-limit alert on Instagram."
            return None
        except Exception:
            return None

    def _locate_creator_post(self, author: str) -> Optional[str]:
        """
        Locates the latest valid Reel or Post from a creator's profile.
        Tries waiting for timeline rendering, scrolling down, and checking the /reels/ tab.
        """
        candidate_selectors = [
            'main a[href*="/p/"]',
            'main a[href*="/reel/"]',
            'article a[href*="/p/"]',
            'article a[href*="/reel/"]',
            'a[href^="/p/"]',
            'a[href^="/reel/"]',
            'a[href*="/p/"]',
            'a[href*="/reel/"]'
        ]

        def _extract_post_url():
            for sel in candidate_selectors:
                try:
                    elements = self.page.query_selector_all(sel)
                    for el in elements:
                        href = el.get_attribute("href") or ""
                        m = re.search(r'/(p|reel)/([A-Za-z0-9_-]{5,})/?', href)
                        if m:
                            post_type = m.group(1)
                            post_code = m.group(2)
                            return f"https://www.instagram.com/{post_type}/{post_code}/"
                except Exception:
                    pass
            return None

        # 1. Wait up to 8s for profile grid to render
        try:
            self.page.wait_for_selector('main a[href*="/p/"], main a[href*="/reel/"], article', timeout=8000)
        except Exception:
            pass

        post_url = _extract_post_url()
        if post_url:
            return post_url

        # 2. Scroll down to trigger lazy loading of post thumbnails
        try:
            self.page.mouse.wheel(0, 450)
            time.sleep(2.0)
            post_url = _extract_post_url()
            if post_url:
                return post_url
        except Exception:
            pass

        # 3. Fallback: Directly visit the /reels/ tab of the creator
        try:
            reels_tab_url = f"https://www.instagram.com/{author}/reels/"
            add_log("INFO", f"Checking reels tab for @{author}: {reels_tab_url}")
            self.page.goto(reels_tab_url, timeout=30000, wait_until="domcontentloaded")
            time.sleep(random.uniform(2.5, 4.0))
            self._dismiss_popups()
            try:
                self.page.wait_for_selector('main a[href*="/reel/"], a[href*="/reel/"]', timeout=6000)
            except Exception:
                pass

            post_url = _extract_post_url()
            if post_url:
                return post_url

            self.page.mouse.wheel(0, 450)
            time.sleep(2.0)
            post_url = _extract_post_url()
            if post_url:
                return post_url
        except Exception:
            pass

        return None

    def discover_posts_by_hashtag(self, hashtag: str, max_posts: int = 4) -> List[Dict[str, Any]]:
        """
        Discovers active, relevant Instagram Reels & Posts directly under a target hashtag
        (e.g., https://www.instagram.com/explore/tags/codinginterview/).
        Extracts fresh post links while respecting post deduplication.
        """
        clean_tag = hashtag.strip().replace("#", "")
        if not clean_tag:
            return []

        tag_url = f"https://www.instagram.com/explore/tags/{clean_tag}/"
        results = []

        with self._lock:
            if not self.ensure_active():
                return []
            if not self.is_logged_in():
                return []

            try:
                add_log("INFO", f"Navigating to hashtag feed: #{clean_tag} ({tag_url})")
                self.page.goto(tag_url, timeout=40000, wait_until="domcontentloaded")
                time.sleep(random.uniform(3.0, 4.5))
                self._dismiss_popups()

                chk = self.check_for_checkpoint()
                if chk:
                    add_log("WARN", f"Checkpoint detected during hashtag discovery: {chk}")
                    return []

                # Wait for post grid
                try:
                    self.page.wait_for_selector('main a[href*="/p/"], main a[href*="/reel/"], a[href*="/reel/"]', timeout=8000)
                except Exception:
                    pass

                # Scroll down slightly to load more posts
                try:
                    self.page.mouse.wheel(0, 500)
                    time.sleep(2.0)
                except Exception:
                    pass

                # Extract candidate links
                anchors = self.page.query_selector_all('main a[href*="/p/"], main a[href*="/reel/"], a[href*="/p/"], a[href*="/reel/"]')
                seen_codes = set()

                for a in anchors:
                    href = a.get_attribute("href") or ""
                    m = re.search(r'/(p|reel)/([A-Za-z0-9_-]{5,})/?', href)
                    if m:
                        post_type = m.group(1)
                        post_code = m.group(2)
                        if post_code in seen_codes:
                            continue
                        seen_codes.add(post_code)

                        full_url = f"https://www.instagram.com/{post_type}/{post_code}/"
                        # Deduplication check
                        if is_post_commented(post_code, full_url):
                            continue

                        results.append({
                            "post_id": post_code,
                            "url": full_url,
                            "author": "creator",
                            "caption": f"Coding interview prep #{clean_tag}",
                            "hashtag": clean_tag
                        })
                        if len(results) >= max_posts:
                            break

                add_log("INFO", f"Discovered {len(results)} fresh candidate post(s) under #{clean_tag}.")
                return results

            except Exception as e:
                add_log("WARN", f"Error exploring #{clean_tag}: {str(e)[:100]}")
                return []

    def post_comment_to_discussion(
        self,
        post_url: str,
        post_data: Dict[str, Any],
        comment_text: str,
        dry_run: bool = True
    ) -> Dict[str, Any]:
        """
        Navigates to an Instagram Reel or post, simulates human reading dwell (20-40s),
        and posts an authentic, link-free advice comment.
        """
        post_id = post_data.get("post_id", "unknown")
        author = post_data.get("author", "creator")
        caption = post_data.get("caption", "")
        hashtag = post_data.get("hashtag", "codinginterview")

        if dry_run:
            msg = f"[DRY RUN] Would comment on Instagram post by @{author}: \"{comment_text[:50]}...\""
            add_log("INFO", msg)
            record_comment(
                post_id=post_id,
                post_url=post_url,
                post_author=author,
                post_caption=caption,
                comment_text=comment_text,
                hashtag=hashtag,
                mode="dry_run",
                status="success"
            )
            return {"success": True, "mode": "dry_run", "message": msg}

        # Hard daily quota check before touching browser
        comments_today = get_comments_today_count()
        if comments_today >= config.daily_comment_limit:
            msg = f"Daily Instagram comment limit reached ({comments_today}/{config.daily_comment_limit}). Skipping."
            add_log("INFO", f"🛑 {msg}")
            return {"success": False, "action": "daily_limit_reached", "message": msg}

        with self._lock:
            if not self.ensure_active():
                err = "Could not activate Instagram browser controller"
                add_log("ERROR", err)
                record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "failed", err)
                return {"success": False, "message": err}

            if not self.is_logged_in():
                err = "Not logged into Instagram. Please run login_instagram.bat first."
                add_log("ERROR", err)
                record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "not_logged_in", err)
                return {"success": False, "message": err, "error_type": "NOT_LOGGED_IN"}

            try:
                add_log("INFO", f"Navigating to Instagram post: {post_url}")
                self.page.goto(post_url, timeout=40000, wait_until="domcontentloaded")
                time.sleep(random.uniform(2.5, 4.0))
                self._dismiss_popups()

                # If navigated to a creator profile URL, automatically locate and open their latest Reel
                curr_url = self.page.url or ""
                if "/reel/" not in curr_url and "/p/" not in curr_url:
                    add_log("INFO", f"On @{author} profile. Locating latest Reel or video post...")
                    located_post = self._locate_creator_post(author)
                    if not located_post:
                        err = f"Could not find any active Reel or post on @{author}'s profile. Skipping."
                        add_log("WARN", err)
                        record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "no_posts_found", err)
                        return {"success": False, "message": err, "error_type": "NO_POSTS_FOUND"}

                    add_log("INFO", f"Opening latest Reel from @{author}: {located_post}")
                    post_url = located_post
                    self.page.goto(located_post, timeout=40000, wait_until="domcontentloaded")
                    time.sleep(random.uniform(2.5, 4.0))
                    self._dismiss_popups()

                # Dynamically extract real post author and caption if unknown
                try:
                    if author == "creator" or not author:
                        author_el = self.page.query_selector('header a[role="link"], article header a, div[role="presentation"] header a')
                        if author_el:
                            t = (author_el.inner_text() or "").strip().split("\n")[0].replace("@", "")
                            if t and len(t) < 35:
                                author = t
                except Exception:
                    pass

                try:
                    caption_el = self.page.query_selector('div[role="dialog"] h1, article h1, div[role="main"] h1, article span[dir="auto"]')
                    if caption_el:
                        extracted_cap = (caption_el.inner_text() or "").strip()
                        if extracted_cap and len(extracted_cap) > 10:
                            caption = extracted_cap
                except Exception:
                    pass

                # Check author cooldown if author was identified
                if author and author != "creator" and is_author_recently_commented(author, hours=168):
                    err = f"Author @{author} was engaged in the last 7 days. Skipping."
                    add_log("INFO", err)
                    return {"success": False, "message": err, "error_type": "AUTHOR_COOLDOWN"}

                # Check negative keywords / layoff sensitivity
                if any(neg in caption.lower() for neg in config.negative_keywords):
                    err = f"Post contains negative/sensitive keywords. Skipping."
                    add_log("INFO", err)
                    return {"success": False, "message": err, "error_type": "SENSITIVE_CONTENT"}

                # Re-generate tailored comment if caption was extracted
                if caption and len(caption) > 15:
                    comment_text = generator.generate(caption, author, hashtag)

                # Check checkpoint after navigation
                chk = self.check_for_checkpoint()
                if chk:
                    add_log("ERROR", f"🛑 CIRCUIT BREAKER: {chk}")
                    record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "checkpoint", chk)
                    return {"success": False, "message": chk, "error_type": "SECURITY_CHECKPOINT"}

                # Human Reading Dwell Emulation (20s - 40s with micro-scrolls)
                dwell = random.uniform(config.min_read_dwell_seconds, config.max_read_dwell_seconds)
                add_log("INFO", f"Simulating watching/reading Reel by @{author} (dwell ~{int(dwell)}s)...")
                time.sleep(dwell * 0.4)
                try:
                    self.page.mouse.wheel(0, random.randint(150, 300))
                except Exception:
                    pass
                time.sleep(dwell * 0.6)

                # Check if comments are disabled on the post
                body_text = self.page.inner_text("body").lower()[:3000]
                if "comments on this post have been limited" in body_text or "comments are turned off" in body_text:
                    err = f"Comments are disabled on Instagram post by @{author}. Skipping."
                    add_log("WARN", err)
                    record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "ignored_locked", err)
                    return {"success": False, "message": err, "error_type": "THREAD_LOCKED"}

                # Step A: Locate Comment input or comment trigger icon
                comment_input = None
                input_selectors = [
                    'textarea[aria-label*="Add a comment" i]',
                    'form textarea',
                    'textarea[placeholder*="Add a comment" i]',
                    'div[role="textbox"][contenteditable="true"]',
                ]
                for sel in input_selectors:
                    el = self.page.query_selector(sel)
                    if el and el.is_visible():
                        comment_input = el
                        break

                if not comment_input:
                    # Click comment bubble icon if input is not directly visible
                    comment_icon = self.page.query_selector('svg[aria-label="Comment"]')
                    if comment_icon and comment_icon.is_visible():
                        comment_icon.click()
                        time.sleep(1.2)
                        for sel in input_selectors:
                            el = self.page.query_selector(sel)
                            if el and el.is_visible():
                                comment_input = el
                                break

                if not comment_input:
                    err = f"Could not find comment box on Instagram post: {post_url}"
                    add_log("WARN", err)
                    record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "failed", err)
                    return {"success": False, "message": err}

                # Step B: Focus and type comment with native synthetic input events
                comment_input.click()
                time.sleep(0.5)

                # Focus and clear any leftover draft in the box
                try:
                    self.page.evaluate("(el) => { if (el) { el.focus(); el.value = ''; } }", comment_input)
                except Exception:
                    pass
                time.sleep(0.3)

                # Type character-by-character with realistic cadence
                for ch in comment_text:
                    self.page.keyboard.type(ch)
                    time.sleep(random.uniform(0.012, 0.030))

                time.sleep(0.6)
                # Dispatch synthetic React input & change events so React activates the "Post" button
                try:
                    self.page.evaluate("""
                        (el) => {
                            if (el) {
                                el.dispatchEvent(new Event('input', { bubbles: true }));
                                el.dispatchEvent(new Event('change', { bubbles: true }));
                            }
                        }
                    """, comment_input)
                except Exception:
                    pass
                time.sleep(1.0)

                # Step C: Submit comment
                add_log("INFO", f"Submitting comment on post by @{author}...")
                submitted = False

                # 1. Look for the Post button within the parent form or page
                post_btn_selectors = [
                    'form button[type="submit"]:has-text("Post")',
                    'form div[role="button"]:has-text("Post")',
                    'div[role="button"]:has-text("Post")',
                    'button:has-text("Post")',
                    'form button[type="submit"]',
                ]

                for p_sel in post_btn_selectors:
                    btn = self.page.query_selector(p_sel)
                    if btn and btn.is_visible():
                        try:
                            # Remove disabled/aria-disabled if present
                            self.page.evaluate("(b) => { if (b) { b.removeAttribute('disabled'); b.setAttribute('aria-disabled', 'false'); } }", btn)
                            btn.click()
                            submitted = True
                            add_log("INFO", f"Triggered Instagram Post button ({p_sel}).")
                            break
                        except Exception:
                            pass

                if not submitted:
                    # Fallback: direct Enter key on the comment box
                    try:
                        comment_input.press("Enter")
                        submitted = True
                        add_log("INFO", "Dispatched Enter key on comment input.")
                    except Exception:
                        self.page.keyboard.press("Enter")
                        submitted = True

                time.sleep(random.uniform(4.0, 6.0))

                # Step D: STRICT SUBMISSION VERIFICATION
                # 1. Check for rate limit / restriction toasts
                body_after = self.page.inner_text("body").lower()[:3500]
                if any(phrase in body_after for phrase in ["try again later", "we restrict certain activity", "action blocked", "couldn't post comment"]):
                    err = "🛑 Instagram rate limit or Action Block detected. Triggering circuit breaker."
                    add_log("ERROR", err)
                    record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "rate_limited", err)
                    return {"success": False, "action": "rate_limited", "error_type": "RATE_LIMITED", "message": err}

                # 2. Check if the comment box was actually cleared
                comment_box_value = ""
                try:
                    comment_box_value = (self.page.evaluate("(el) => el ? (el.value || el.innerText || '') : ''", comment_input) or "").strip()
                except Exception:
                    pass

                # If the textarea still holds the exact comment text, the submission failed!
                if comment_box_value and comment_box_value == comment_text.strip():
                    add_log("WARN", "Comment box still contains text after submit. Retrying with force click...")
                    retry_btn = self.page.query_selector('div[role="button"]:has-text("Post"), button:has-text("Post"), form button[type="submit"]')
                    if retry_btn:
                        try:
                            self.page.evaluate("(b) => { if (b) { b.click(); } }", retry_btn)
                            time.sleep(3.5)
                            comment_box_value = (self.page.evaluate("(el) => el ? (el.value || el.innerText || '') : ''", comment_input) or "").strip()
                        except Exception:
                            pass

                if comment_box_value and comment_box_value == comment_text.strip():
                    err = f"Comment was typed but could not be submitted (Post button was unresponsive) on {post_url}."
                    add_log("WARN", err)
                    record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "failed", err)
                    return {"success": False, "message": err}

                # Confirmed: textarea was cleared and no error banners appeared
                add_log("SUCCESS", f"✅ Successfully posted comment under Instagram post by @{author}!")
                record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "success")
                return {"success": True, "action": "comment_placed", "author": author, "comment": comment_text}

            except Exception as ex:
                err = f"Exception placing Instagram comment: {str(ex)[:150]}"
                add_log("ERROR", err)
                record_comment(post_id, post_url, author, caption, comment_text, hashtag, "live", "failed", err)
                return {"success": False, "message": err}


controller = InstagramBrowserController()

