import os
import re
import time
import random
import hashlib
import threading
import subprocess
import urllib.parse
from typing import Dict, Any, Optional, List
from playwright.sync_api import sync_playwright

from .config import config
from .database import (
    add_log, record_post, record_comment,
    is_post_commented, is_author_recently_commented, save_scanned_post
)


class FacebookBrowserController:
    """
    Playwright-powered stealth visual browser controller for autonomous Facebook posting.
    Supports persistent user sessions, Facebook Group and Feed image uploads,
    caption formatting, human typing emulation, and checkpoint / restriction detection.
    """

    def __init__(self):
        self._playwright = None
        self.context = None
        self.page = None
        self.is_running = False
        self._thread_id = None
        self._lock = threading.RLock()

    def _cleanup_profile_locks(self, data_dir: Optional[str] = None):
        """
        Forcefully terminates any orphaned Chrome/Chromium processes locking the profile
        and clears residual lock files (lockfile, SingletonLock) to permanently prevent the
        'Opening in existing browser session' and 'ProcessSingleton' collision errors.
        """
        if not data_dir:
            data_dir = config.browser_data_dir
            if not os.path.isabs(data_dir):
                data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), data_dir)
        data_dir_normalized = os.path.abspath(data_dir).replace('/', '\\')

        if not os.path.exists(data_dir_normalized):
            return

        if os.name == "nt":
            escaped_dir = data_dir_normalized.replace("'", "''")
            ps_script = (
                f"$target = '{escaped_dir}';\n"
                f"Get-CimInstance Win32_Process | Where-Object {{\n"
                f"    ($_.Name -match '^chrom(e|ium)\\.exe$') -and ($_.CommandLine -like ('*' + $target + '*'))\n"
                f"}} | ForEach-Object {{\n"
                f"    try {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }} catch {{}}\n"
                f"}}"
            )
            try:
                subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                    capture_output=True,
                    timeout=8,
                    creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
                )
            except Exception:
                pass

        # Remove lock files from data directory and Default subfolder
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
        """Returns True if the browser context and page are active and responsive."""
        if not self.is_running or not self.context or not self.page:
            return False
        if self._thread_id != threading.get_ident():
            return False
        try:
            return not self.page.is_closed()
        except Exception:
            return False

    def ensure_active(self, headless: Optional[bool] = None) -> bool:
        """Ensures an active browser context exists, restarting if closed."""
        with self._lock:
            if not self.is_alive():
                self.stop()
                return self.start(headless=headless)
            return True

    def start(self, headless: Optional[bool] = None) -> bool:
        """Launches Playwright with a persistent user data directory to preserve Facebook login state."""
        with self._lock:
            if self.is_alive():
                return True

            self.stop()

            # Browser visibility: defaults to visual (headless=False) so actions are visible,
            # or runs silently in background if FB_HEADLESS=true.
            if headless is not None:
                use_headless = headless
            else:
                use_headless = config.headless

            data_dir = config.browser_data_dir
            if not os.path.isabs(data_dir):
                data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), data_dir)
            data_dir = os.path.abspath(data_dir)
            os.makedirs(data_dir, exist_ok=True)

            # Pre-emptively purge zombie processes and lock files before spawning Playwright
            self._cleanup_profile_locks(data_dir)
            time.sleep(0.3)

            try:
                self._thread_id = threading.get_ident()
                self._playwright = sync_playwright().start()

                # Anti-detection stealth flags
                args = [
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-extensions",
                    "--disable-background-networking",
                    "--disable-default-apps",
                    "--disable-sync",
                    "--mute-audio",
                    "--no-first-run",
                    "--disable-features=Translate,OptimizationHints,MediaRouter",
                ]
                if os.name != "nt":
                    args.extend([
                        "--disable-dev-shm-usage",
                        "--disable-gpu",
                        "--disable-software-rasterizer",
                    ])

                # Detect authentic system Google Chrome binary on Windows
                chrome_candidates = [
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
                ]
                chrome_path = next((p for p in chrome_candidates if os.path.exists(p)), None)

                launch_kwargs = {
                    "user_data_dir": data_dir,
                    "headless": use_headless,
                    "viewport": {"width": 1280, "height": 850},
                    "args": args,
                    "ignore_default_args": ["--enable-automation"],
                }
                if chrome_path:
                    launch_kwargs["executable_path"] = chrome_path

                # When running on Windows with Chrome channel, omit synthetic user-agent so real
                # Chrome provides its authentic User-Agent, Sec-CH-UA, and Client Hints
                if os.name != "nt":
                    launch_kwargs["user_agent"] = (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/131.0.0.0 Safari/537.36"
                    )

                def _try_launch():
                    if os.name == "nt":
                        try:
                            return self._playwright.chromium.launch_persistent_context(**launch_kwargs)
                        except Exception as e_chrome:
                            add_log("WARN", f"Direct Chrome launch notice: {str(e_chrome)[:120]}. Retrying...")
                            self._cleanup_profile_locks(data_dir)
                            time.sleep(0.5)
                    return self._playwright.chromium.launch_persistent_context(**launch_kwargs)

                self.context = _try_launch()
                self.page = self.context.pages[0] if self.context.pages else self.context.new_page()

                # Anti-detection stealth script injection
                stealth_js = """
                try {
                    const proto = Object.getPrototypeOf(navigator);
                    if ('webdriver' in proto) {
                        delete proto.webdriver;
                    }
                } catch(e) {}
                """
                self.page.add_init_script(stealth_js)
                self.is_running = True
                add_log("INFO", f"Facebook browser controller started (headless={use_headless})")
                return True
            except Exception as e:
                add_log("ERROR", f"Failed to start Facebook browser: {str(e)}")
                self.stop()
                return False

    def _dismiss_cookie_and_privacy_banners(self):
        """Auto-dismisses cookie, privacy, or notification consent dialogues if present."""
        if not self.page:
            return
        cookie_selectors = [
            'div[aria-label="Allow all cookies"][role="button"]',
            'div[aria-label="Allow essential and optional cookies"][role="button"]',
            'button:has-text("Allow essential and optional cookies")',
            'button:has-text("Accept all")',
            'button:has-text("Allow all")',
            'button:has-text("Decline optional cookies")',
            'div[role="button"]:has-text("Decline optional cookies")',
            'div[aria-label="Close"][role="button"]',
        ]
        for c_sel in cookie_selectors:
            try:
                c_btn = self.page.query_selector(c_sel)
                if c_btn and c_btn.is_visible():
                    c_btn.click()
                    time.sleep(1.0)
                    break
            except Exception:
                pass

    def _human_type(self, text: str):
        """Simulates realistic human typing with micro-delays, newline preservation, and natural cadence."""
        for line_idx, line in enumerate(text.splitlines()):
            if line_idx > 0:
                self.page.keyboard.press("Shift+Enter")
                time.sleep(random.uniform(0.12, 0.28))

            words = line.split(" ")
            for w_idx, word in enumerate(words):
                if w_idx > 0:
                    self.page.keyboard.type(" ", delay=random.uniform(20, 45))
                for ch in word:
                    self.page.keyboard.type(ch, delay=random.uniform(25, 60))
                    if ch in (",", ".", "!", "?", ":", "—"):
                        time.sleep(random.uniform(0.08, 0.20))
                time.sleep(random.uniform(0.04, 0.10))

    def stop(self):
        """Cleanly halts the browser session and frees memory."""
        with self._lock:
            try:
                if self.page:
                    try:
                        self.page.close()
                    except Exception:
                        pass
                if self.context:
                    try:
                        self.context.close()
                    except Exception:
                        pass
                if self._playwright:
                    try:
                        self._playwright.stop()
                    except Exception:
                        pass
            except Exception:
                pass
            finally:
                self._playwright = None
                self.context = None
                self.page = None
                self.is_running = False
                self._thread_id = None
                try:
                    self._cleanup_profile_locks()
                except Exception:
                    pass

    def is_logged_in(self) -> bool:
        """Verifies if the current browser session has an authenticated Facebook account."""
        with self._lock:
            if not self.ensure_active():
                return False

            try:
                if "facebook.com" not in self.page.url:
                    self.page.goto("https://www.facebook.com/", timeout=30000, wait_until="commit")
                    time.sleep(2.5)

                curr_url = self.page.url.lower()

                # Check for security checkpoint / locked account / challenge
                checkpoint_cues = ["checkpoint", "recover", "two_step_verification", "login/device-based"]
                if any(cue in curr_url for cue in checkpoint_cues):
                    add_log("WARN", f"Facebook security checkpoint/challenge active ({curr_url}).")
                    return False

                # Check for login form or logged out cues
                if "/login" in curr_url:
                    return False

                login_inputs = self.page.query_selector('input[name="email"], input[name="pass"], button[name="login"]')
                if login_inputs and login_inputs.is_visible():
                    return False

                # Check for logged-in UI elements
                logged_in_selectors = [
                    'div[aria-label="Your profile"]',
                    'svg[aria-label="Your profile"]',
                    'div[aria-label="Account controls and settings"]',
                    'a[href*="/me/"]',
                    'div[role="navigation"]',
                    'div[role="button"]:has-text("What\'s on your mind")',
                    'div[role="button"]:has-text("Write something")',
                ]
                for sel in logged_in_selectors:
                    el = self.page.query_selector(sel)
                    if el and el.is_visible():
                        return True

                cookies = self.context.cookies()
                has_c_user = any(c.get("name") == "c_user" for c in cookies)
                return has_c_user
            except Exception as e:
                add_log("WARN", f"Facebook session check notice: {str(e)[:100]}")
                return False

    def get_account_health(self) -> Dict[str, Any]:
        """
        Inspects account state for active security checkpoints, restrictions, or blocks.
        """
        with self._lock:
            if not self.ensure_active():
                return {"authenticated": False, "status": "browser_not_started"}

            try:
                if not self.is_logged_in():
                    curr_url = self.page.url.lower()
                    if "checkpoint" in curr_url or "recover" in curr_url:
                        return {
                            "authenticated": False,
                            "status": "CHECKPOINT_REQUIRED",
                            "message": "Facebook security checkpoint active. Manual verification required via login_facebook.bat."
                        }
                    return {"authenticated": False, "status": "logged_out"}

                page_body = self.page.inner_text("body").lower()[:3000]
                is_blocked = (
                    "temporarily blocked" in page_body
                    or "you can't post right now" in page_body
                    or "temporarily restricted" in page_body
                    or "misuse of this feature" in page_body
                )

                return {
                    "authenticated": True,
                    "status": "RESTRICTED" if is_blocked else "HEALTHY",
                    "is_blocked": is_blocked,
                    "can_post_live": not is_blocked
                }
            except Exception as e:
                return {"authenticated": False, "error": str(e)}

    def post_image_to_group(
        self,
        target_group: str,
        caption: str,
        image_path: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Submits an image post to a specified Facebook Group or the user's Feed.
        """
        clean_target = target_group.strip()
        is_feed = clean_target.lower() in ("feed", "home", "profile", "")

        # Guard: Standalone posts on feed are handled directly by the Marketing Team
        if is_feed or config.daily_post_limit == 0 or config.engine_mode == "comments":
            msg = "Feed posting is disabled in the automation engine. Standalone feed posts are handled manually by the Marketing Team; the engine exclusively manages comments."
            add_log("INFO", f"ℹ️ {msg}")
            return {"success": False, "message": msg, "disabled": True, "feed_posts_managed_by": "Marketing Team"}

        # 1. Validate image file
        if not os.path.exists(image_path):
            err = f"Image file not found: {image_path}"
            add_log("ERROR", err)
            record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
            return {"success": False, "message": err}

        # 2. Dry run simulation
        if dry_run:
            msg = f"[DRY RUN] Would submit image post to Facebook {clean_target} with {os.path.basename(image_path)}"
            add_log("INFO", msg)
            record_post(clean_target, caption, image_path, "https://facebook.com/dry-run", "dry_run", "success")
            return {"success": True, "mode": "dry_run", "message": msg}

        with self._lock:
            if not self.ensure_active():
                err = "Could not start Facebook browser controller"
                add_log("ERROR", err)
                record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                return {"success": False, "message": err}

            # 3. Verify authentication
            if not self.is_logged_in():
                err = "Not logged into Facebook. Please run login_facebook.bat to log into your account."
                add_log("ERROR", f"❌ {clean_target}: {err}")
                record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                return {"success": False, "message": err, "error_type": "NOT_LOGGED_IN"}

            try:
                # 4. Navigate to Target Group or Feed
                if is_feed:
                    nav_url = "https://www.facebook.com/"
                elif clean_target.startswith("http://") or clean_target.startswith("https://"):
                    nav_url = clean_target
                elif clean_target.isdigit():
                    nav_url = f"https://www.facebook.com/groups/{clean_target}"
                else:
                    nav_url = f"https://www.facebook.com/groups/{clean_target}"

                add_log("INFO", f"Navigating to Facebook destination: {nav_url}")
                self.page.goto(nav_url, timeout=40000, wait_until="domcontentloaded")
                time.sleep(random.uniform(3.0, 5.0))

                # Auto-dismiss cookie or privacy consent dialogues
                self._dismiss_cookie_and_privacy_banners()

                # Check if navigated to checkpoint or restriction
                curr_url = self.page.url.lower()
                if "checkpoint" in curr_url or "recover" in curr_url:
                    err = "Facebook security checkpoint triggered. Automated posting paused for account safety."
                    add_log("ERROR", f"🛑 {err}")
                    record_post(clean_target, caption, image_path, None, "live", "checkpoint", error_message=err)
                    return {"success": False, "message": err, "error_type": "CHECKPOINT_REQUIRED"}

                # 5. Open Post Composer
                trigger_selectors = [
                    'div[role="button"]:has-text("Write something...")',
                    'div[role="button"]:has-text("What\'s on your mind")',
                    'div[role="button"]:has-text("Create a public post")',
                    'div[role="button"]:has-text("Create post")',
                    'div[data-pagelet="GroupInlineComposer"] div[role="button"]',
                    'div[data-pagelet="FeedInlineComposer"] div[role="button"]',
                    'div[role="region"] div[role="button"]:has-text("Write")',
                ]
                composer_opened = False
                for sel in trigger_selectors:
                    btn = self.page.query_selector(sel)
                    if btn and btn.is_visible():
                        btn.click()
                        composer_opened = True
                        time.sleep(random.uniform(2.0, 3.5))
                        break

                if not composer_opened:
                    err = f"Could not find Post Composer button on {nav_url} (May need to join group or reload)"
                    add_log("ERROR", f"{clean_target}: {err}")
                    record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                    return {"success": False, "message": err, "error_type": "COMPOSER_NOT_FOUND"}

                # 6. Locate Post Composer Dialog (specifically target Create post / composer, not notifications or menus)
                dialog = None
                for d in self.page.query_selector_all('div[role="dialog"]'):
                    d_text = (d.inner_text() or "").lower()
                    if "create post" in d_text or "what's on your mind" in d_text or "add to your post" in d_text:
                        dialog = d
                        break
                if not dialog:
                    dialog = self.page.query_selector('div[role="dialog"]:has-text("Create post"), div[aria-label="Create a post"][role="dialog"]')
                composer_container = dialog if dialog else self.page

                # 7. Type Post Caption using Human Typing Cadence
                textbox = None
                textbox_selectors = [
                    'div[role="textbox"][contenteditable="true"]',
                    'div[aria-label*="What\'s on your mind" i]',
                    'div[aria-label*="Write something" i]',
                    'div[aria-label*="Create a post" i]',
                    'div[role="dialog"] div[role="textbox"]',
                ]
                for sel in textbox_selectors:
                    el = composer_container.query_selector(sel) if composer_container != self.page else self.page.query_selector(sel)
                    if el and el.is_visible():
                        textbox = el
                        break

                if textbox:
                    textbox.click()
                    time.sleep(0.5)
                    try:
                        self._human_type(caption)
                    except Exception:
                        self.page.keyboard.insert_text(caption)
                    time.sleep(random.uniform(1.5, 2.5))
                else:
                    add_log("WARN", "Could not locate dedicated text box; proceeding with media upload.")

                # 8. Upload Infographic Image Card
                file_input = composer_container.query_selector('input[type="file"], input[type="file"][accept*="image"]')
                if not file_input:
                    # Click photo/video icon to reveal file input
                    for icon_sel in [
                        'div[aria-label*="Photo/video" i]',
                        'div[aria-label*="Photo" i]',
                        'img[src*="photo"]',
                    ]:
                        p_btn = composer_container.query_selector(icon_sel)
                        if p_btn and p_btn.is_visible():
                            p_btn.click()
                            time.sleep(1.5)
                            file_input = composer_container.query_selector('input[type="file"]')
                            break

                if not file_input:
                    err = "Could not locate file input to attach image card"
                    add_log("ERROR", f"{clean_target}: {err}")
                    record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                    return {"success": False, "message": err, "error_type": "FILE_INPUT_NOT_FOUND"}

                abs_img = os.path.abspath(image_path)
                add_log("INFO", f"Attaching image card: {os.path.basename(abs_img)}")
                file_input.set_input_files(abs_img)

                # Wait for upload processing and preview thumbnail
                time.sleep(random.uniform(4.0, 6.0))

                # Check for intermediate "Next" button in multi-step group dialogs
                next_btn = composer_container.query_selector('div[aria-label="Next"][role="button"]:not([aria-disabled="true"]), button:has-text("Next")')
                if next_btn and next_btn.is_visible():
                    add_log("INFO", "Acknowledging intermediate Next step in group dialog...")
                    next_btn.click()
                    time.sleep(random.uniform(1.5, 2.5))

                # 9. Locate and Click Submit "Post" Button inside Composer
                post_btn = None
                for _ in range(15):
                    time.sleep(1.0)
                    for candidate in composer_container.query_selector_all('div[role="button"], button'):
                        if not candidate.is_visible():
                            continue
                        txt = (candidate.inner_text() or "").strip()
                        aria = (candidate.get_attribute("aria-label") or "").strip()
                        # Strictly match "Post" or "Publish" and explicitly reject "Add to your post" toolbar
                        if txt in ("Post", "Publish") or aria in ("Post", "Publish"):
                            if "add to" not in txt.lower() and "add to" not in aria.lower():
                                is_dis = candidate.get_attribute("aria-disabled") == "true" or candidate.get_attribute("disabled") is not None
                                if not is_dis:
                                    post_btn = candidate
                                    break
                    if post_btn:
                        break

                if not post_btn:
                    err = "Submit Post button not found or remained disabled after media upload"
                    add_log("ERROR", f"{clean_target}: {err}")
                    record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                    return {"success": False, "message": err, "error_type": "POST_BUTTON_DISABLED"}

                add_log("INFO", f"Submitting post to Facebook {clean_target}...")
                clicked = False
                try:
                    post_btn.click(force=True, timeout=8000)
                    clicked = True
                except Exception:
                    pass

                if not clicked:
                    try:
                        post_btn.evaluate("el => el.click()")
                        clicked = True
                    except Exception:
                        pass

                if not clicked:
                    try:
                        self.page.keyboard.press("Control+Enter")
                    except Exception:
                        pass

                # 10. Wait for submission to complete & Create Post dialog to close
                submission_success = False
                for sec in range(25):
                    time.sleep(1.0)
                    # Check for error or block alerts
                    body_snippet = self.page.inner_text("body").lower()[:3000]
                    if (
                        "temporarily blocked" in body_snippet
                        or "limit how often you can post" in body_snippet
                        or "you can't post right now" in body_snippet
                        or "temporarily restricted" in body_snippet
                        or "misuse of this feature" in body_snippet
                    ):
                        warn = "Facebook flagged activity: Temporary posting block detected."
                        add_log("ERROR", f"🛑 {warn}")
                        record_post(clean_target, caption, image_path, None, "live", "rate_limited", error_message=warn)
                        return {"success": False, "message": warn, "error_type": "RATE_LIMITED"}

                    # Check if the Create Post dialog closed
                    open_dialog = None
                    for d in self.page.query_selector_all('div[role="dialog"]'):
                        dt = (d.inner_text() or "").lower()
                        if "create post" in dt or "what's on your mind" in dt:
                            open_dialog = d
                            break
                    if not open_dialog or not open_dialog.is_visible():
                        submission_success = True
                        break

                # 11. Extract Canonical Permalink for the newly published post
                resolved_post_url = None

                # Strategy A: Check for "View post" / "View" toast snackbar notification
                try:
                    for _ in range(5):
                        time.sleep(1.0)
                        for toast_sel in [
                            'div[role="alert"] a[href]',
                            'div[data-pagelet*="Toast"] a[href]',
                            'div[aria-live="polite"] a[href]',
                            'div[role="status"] a[href]',
                            'a:has-text("View post")',
                            'a:has-text("View")',
                        ]:
                            for t_link in self.page.query_selector_all(toast_sel):
                                try:
                                    if t_link.is_visible():
                                        href = t_link.get_attribute("href")
                                        if href and not href.startswith("#") and "login_alerts" not in href:
                                            full_url = href if href.startswith("http") else f"https://www.facebook.com{href}"
                                            resolved_post_url = full_url
                                            break
                                except Exception:
                                    pass
                            if resolved_post_url:
                                break
                        if resolved_post_url:
                            add_log("INFO", f"Captured post permalink from notification toast: {resolved_post_url}")
                            break
                except Exception:
                    pass

                # Strategy B: Check the top feed unit / article for photo or permalink anchor
                if not resolved_post_url:
                    try:
                        extracted = self.page.evaluate("""() => {
                            const feedUnits = Array.from(document.querySelectorAll('div[role="feed"] > div, div[role="article"], div[data-pagelet*="FeedUnit"]'));
                            for (const unit of feedUnits.slice(0, 4)) {
                                // 1. Photo permalink (image cards)
                                const photoA = unit.querySelector('a[href*="/photo/"], a[href*="/photo.php"], a[href*="fbid="]');
                                if (photoA && photoA.href && !photoA.href.includes('/login_alerts/')) {
                                    return photoA.href;
                                }
                                // 2. Direct post permalink (timestamp link)
                                const postA = unit.querySelector('a[href*="/posts/"], a[href*="permalink.php"], a[href*="/permalink/"], a[href*="story.php"]');
                                if (postA && postA.href) {
                                    return postA.href;
                                }
                            }
                            // Fallback: search for any link near top with "Just now" or relative timestamp
                            const allA = Array.from(document.querySelectorAll('a[href]'));
                            for (const a of allA) {
                                const txt = (a.innerText || '').toLowerCase().trim();
                                const aria = (a.getAttribute('aria-label') || '').toLowerCase().trim();
                                if (txt === 'just now' || txt.includes('sec') || txt === '1 m' || aria.includes('just now')) {
                                    if (a.href && (a.href.includes('/posts/') || a.href.includes('permalink') || a.href.includes('fbid=') || a.href.includes('/photo/'))) {
                                        return a.href;
                                    }
                                }
                            }
                            return null;
                        }""")
                        if extracted:
                            resolved_post_url = extracted
                            add_log("INFO", f"Captured post permalink from feed unit: {resolved_post_url}")
                    except Exception:
                        pass

                # Fallback if no specific permalink could be captured
                if not resolved_post_url:
                    if not is_feed:
                        resolved_post_url = nav_url
                    else:
                        resolved_post_url = None

                if not submission_success:
                    # Some groups display a "Submitted for admin approval" banner or keep dialog briefly
                    page_body = self.page.inner_text("body").lower()[:2000]
                    if "admin approval" in page_body or "submitted" in page_body or "pending" in page_body:
                        add_log("INFO", f"✅ Post submitted to {clean_target} (Pending Admin Approval).")
                        record_post(clean_target, caption, image_path, resolved_post_url, "live", "pending_approval")
                        return {"success": True, "status": "pending_approval", "post_url": resolved_post_url}

                    err = f"Post submission could not be verified on {clean_target}"
                    add_log("ERROR", err)
                    record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                    return {"success": False, "message": err, "error_type": "SUBMISSION_UNVERIFIED"}

                add_log("SUCCESS", f"✅ Successfully published image post to Facebook {clean_target}!")
                record_post(clean_target, caption, image_path, resolved_post_url, "live", "success")
                return {"success": True, "post_url": resolved_post_url}

            except Exception as ex:
                err = f"Exception during Facebook submission: {str(ex)[:150]}"
                add_log("ERROR", f"{clean_target}: {err}")
                record_post(clean_target, caption, image_path, None, "live", "failed", error_message=err)
                return {"success": False, "message": err}

    def scan_group_discussions(
        self,
        target_group: str,
        keywords: List[str],
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Scans Facebook for active discussions matching target keywords.
        Supports Facebook Groups, public keyword search (search/posts/?q=...), and general feeds.
        Extracts author, post text, and post element references for autonomous commenting.
        """
        clean_target = target_group.strip()
        is_feed_or_search = (
            clean_target.lower() in ("feed", "home", "profile", "", "search")
            or clean_target.lower().startswith("search:")
            or clean_target.lower().startswith("kw:")
        )

        with self._lock:
            if not self.ensure_active():
                return []
            if not self.is_logged_in():
                add_log("WARN", "Not logged into Facebook. Cannot scan discussions.")
                return []

            active_kw = None
            is_search = False
            if is_feed_or_search:
                if clean_target.lower().startswith("search:"):
                    active_kw = clean_target.split(":", 1)[1].strip()
                elif clean_target.lower().startswith("kw:"):
                    active_kw = clean_target.split(":", 1)[1].strip()
                elif keywords:
                    active_kw = random.choice(keywords)
                else:
                    active_kw = "trading"
                nav_url = f"https://www.facebook.com/search/posts/?q={urllib.parse.quote_plus(active_kw)}"
                is_search = True
            elif clean_target.startswith("http://") or clean_target.startswith("https://"):
                nav_url = clean_target
                is_search = "search/posts" in nav_url
                if is_search:
                    parsed = urllib.parse.urlparse(nav_url)
                    qs = urllib.parse.parse_qs(parsed.query)
                    active_kw = qs.get("q", [keywords[0] if keywords else "trading"])[0]
            elif clean_target.isdigit():
                nav_url = f"https://www.facebook.com/groups/{clean_target}"
                is_search = False
            else:
                nav_url = f"https://www.facebook.com/groups/{clean_target}"
                is_search = False

            try:
                curr_url = self.page.url.rstrip("/")
                if nav_url.rstrip("/") not in curr_url:
                    log_target = f"search for '{active_kw}'" if is_search else nav_url
                    add_log("INFO", f"Navigating to scan discussions: {log_target}")
                    self.page.goto(nav_url, timeout=35000, wait_until="domcontentloaded")
                    time.sleep(random.uniform(3.0, 5.0))
                    self._dismiss_cookie_and_privacy_banners()

                # Try applying "Recent posts" filter on Facebook search sidebar if available
                if is_search:
                    try:
                        for recent_sel in [
                            'input[type="checkbox"][aria-label*="Recent" i]',
                            'div[role="switch"][aria-label*="Recent" i]',
                            'div[role="radio"]:has-text("Recent")',
                            'span:has-text("Recent posts")',
                            'span:has-text("Most recent")'
                        ]:
                            r_btn = self.page.query_selector(recent_sel)
                            if r_btn and r_btn.is_visible():
                                r_btn.click()
                                add_log("DEBUG", f"Applied 'Recent posts' filter for '{active_kw}'")
                                time.sleep(random.uniform(2.5, 3.5))
                                break
                    except Exception:
                        pass

                scanned_items = []
                seen_snippets = set()

                post_selectors = [
                    'div[role="article"]',
                    'div[role="feed"] > div',
                    'div[data-pagelet*="FeedUnit"]',
                    'div[data-virtualized="false"]',
                ]

                # Progressive deep scrolling: scroll past top viral/mega posts across multiple passes
                for scroll_pass in range(4):
                    if len(scanned_items) >= max_results:
                        break

                    # Scroll down to lazy load new discussions
                    scroll_iters = 4 if scroll_pass == 0 else 5
                    for _ in range(scroll_iters):
                        try:
                            if not self.page or self.page.is_closed():
                                break
                            self.page.mouse.wheel(0, random.randint(800, 1400))
                            time.sleep(random.uniform(1.2, 1.8))
                        except Exception:
                            break

                    if not self.page or self.page.is_closed():
                        break

                    # Re-query elements after scrolling
                    elements = []
                    try:
                        for p_sel in post_selectors:
                            found = self.page.query_selector_all(p_sel)
                            if found and len(found) > 1:
                                elements = found
                                break
                    except Exception:
                        break

                    add_log("DEBUG", f"Pass {scroll_pass} on '{active_kw}': Found {len(elements)} candidate containers.")

                    for el in elements:
                        if len(scanned_items) >= max_results:
                            break
                        try:
                            item = self._extract_discussion_post(el, clean_target, is_search, active_kw, keywords, nav_url, seen_snippets)
                            if item:
                                scanned_items.append(item)
                        except Exception as ex:
                            add_log("DEBUG", f"Error extracting post container: {str(ex)[:100]}")
                            continue

                log_desc = f"keyword search '{active_kw}'" if is_search else clean_target
                add_log("INFO", f"Scanned {log_desc}: Discovered {len(scanned_items)} discussion(s) matching keywords.")
                return scanned_items
            except Exception as e:
                err_str = str(e)
                if "closed" in err_str.lower():
                    add_log("WARN", f"Browser was closed during scan. Resetting session for automatic restart.")
                    self.stop()
                else:
                    add_log("WARN", f"Error scanning {clean_target}: {err_str[:120]}")
                return []

    def _extract_discussion_post(
        self,
        el,
        clean_target: str,
        is_search: bool,
        active_kw: str,
        keywords: List[str],
        nav_url: str,
        seen_snippets: set
    ) -> Optional[Dict[str, Any]]:
        try:
            raw_txt = (el.inner_text() or "").strip()
        except Exception as ex:
            add_log("DEBUG", f"Failed reading container inner_text: {ex}")
            return None

        if len(raw_txt) < 25:
            return None
        snippet = raw_txt[:80].lower()
        if snippet in seen_snippets:
            return None
        seen_snippets.add(snippet)

        # Extract author cleanly
        author = "Trader"
        for h in el.query_selector_all("h2, h3, strong, a[role='link'] span"):
            ht = (h.inner_text() or "").strip()
            if ht and not any(skip in ht.lower() for skip in [
                "follow", "share", "comment", "like", "facebook",
                "search", "sponsored", "online status indicator"
            ]):
                author = ht.split("·")[0].split("\n")[0].strip()
                break

        # Skip our own account posts to avoid commenting on our own content
        author_lower = author.lower()
        if any(self_id in author_lower for self_id in ["bright axis", "spikesignals"]):
            return None

        # Filter out known mega media and celebrity accounts
        if any(mega in author_lower for mega in config.mega_accounts_blacklist):
            add_log("DEBUG", f"Skipping mega media account: {author}")
            return None

        # Filter out verified accounts (blue checkmarks / mega official pages)
        if config.skip_verified_accounts:
            is_verified = False
            for v_sel in [
                'svg[aria-label*="verified" i]',
                'span[aria-label*="verified" i]',
                'div[aria-label*="verified" i]',
                'i[aria-label*="verified" i]',
                'svg[aria-label="Verified account"]'
            ]:
                if el.query_selector(v_sel):
                    is_verified = True
                    break
            if is_verified:
                add_log("DEBUG", f"Skipping verified mega account: {author}")
                return None

        # Extract clean message text
        text = ""
        for m in el.query_selector_all('div[dir="auto"], div[data-ad-preview="message"]'):
            mt = (m.inner_text() or "").strip()
            if len(mt) > 25 and not mt.lower().startswith("facebook"):
                text = mt
                break
        if not text:
            text = (el.inner_text() or "").strip()

        if len(text) < 25:
            return None

        text_clean = text.replace("… See more", "").replace("See more", "").strip()
        text_lower = text_clean.lower()

        # Check if post is inside an unjoined group (posts with "Join" button require admin approval, causing "Pending" status)
        is_unjoined_group = False
        for join_sel in [
            'span:has-text("Join")',
            'div[aria-label*="Join" i][role="button"]',
            'div[role="button"]:has-text("Join")',
            'a:has-text("Join")'
        ]:
            j_el = el.query_selector(join_sel)
            if j_el and j_el.is_visible():
                j_txt = (j_el.inner_text() or "").strip().lower()
                if j_txt in ("join", "join group", "+ join"):
                    is_unjoined_group = True
                    break
        if is_unjoined_group:
            add_log("DEBUG", f"Skipping unjoined group post by {author} (prevents 'Pending' comment status)")
            return None

        # Check negative keywords filter
        if any(neg in text_lower for neg in config.negative_keywords):
            return None

        # Additional off-topic blacklist (IPTV, firestick, downloader, streaming, etc.)
        off_topic_words = ["downloader", "firestick", "fire tv", "sky glass", "iptv", "codes", "apk", "stream", "streaming"]
        if any(ot in text_lower for ot in off_topic_words):
            return None

        # Strict Financial / Trading Context Verification
        financial_indicators = [
            "crypto", "cryptocurrency", "cryptos", "bitcoin", "ethereum", "trading", "trader", "traders",
            "trade", "trades", "chart", "charts", "stock", "stocks", "forex", "gold", "market", "markets",
            "nasdaq", "sp500", "s&p", "spy", "qqq", "dow", "nyse", "wall street", "wallstreet",
            "bullish", "bearish", "liquidity", "support", "resistance", "breakout", "sell-off", "rally", "orderbook",
            "altcoin", "altcoins", "alt coin", "alt coins", "altseason", "alt season", "solana", "binance",
            "investing", "investor", "investors", "leverage", "scalping", "portfolio", "etf", "etfs", "defi",
            "token", "tokens", "coin", "coins", "futures", "options", "pnl", "long", "short", "entry", "stoploss",
            "gem", "gems", "dip", "dips", "hodl", "holding",
            "eurusd", "gbpusd", "xauusd", "usdjpy", "dxy", "dax", "ftse", "wti", "crude", "brent", "fed", "fomc", "cpi", "macro"
        ]
        has_text_context = any(
            re.search(rf"\b{re.escape(term)}\b", text_lower)
            for term in financial_indicators
        )
        has_author_context = any(
            re.search(rf"\b{re.escape(term)}\b", author_lower)
            for term in ["crypto", "bitcoin", "trading", "trader", "forex", "stock", "stocks", "market", "altcoin", "finance", "investor", "spy", "qqq", "nasdaq", "options", "futures"]
        )
        has_financial_context = has_text_context or has_author_context
        if not has_financial_context:
            add_log("DEBUG", f"Skipping non-financial post by {author}: '{text_clean[:60]}...'")
            return None

        # Match target keywords
        matched_kw = None
        if is_search and active_kw:
            if active_kw.lower() in text_lower or has_financial_context:
                matched_kw = active_kw
        else:
            for kw in keywords:
                if re.search(rf"\b{re.escape(kw.lower())}\b", text_lower):
                    matched_kw = kw
                    break

        if not matched_kw:
            add_log("DEBUG", f"Skipping post by {author} - keyword not matched: '{text_clean[:60]}...'")
            return None

        # Engagement Filtering: Skip mega viral posts with thousands of reactions or comments
        likes_count = 0
        comments_count = 0
        try:
            # Look strictly inside reaction counters and action toolbars (avoid general post body spans)
            reaction_spans = el.query_selector_all('span[role="toolbar"] span, div[aria-label*="reaction" i] span, div[aria-label*="Like" i] span')
            for span in reaction_spans:
                st = (span.inner_text() or "").strip()
                st_low = st.lower()
                if "comment" in st_low:
                    num_part = st_low.split("comment")[0].strip()
                    if "k" in num_part:
                        comments_count = int(float(num_part.replace("k", "")) * 1000)
                    elif "m" in num_part:
                        comments_count = int(float(num_part.replace("m", "")) * 1000000)
                    elif num_part.isdigit():
                        comments_count = int(num_part)
                elif "k" in st_low and len(st_low) <= 6:
                    clean_k = st_low.replace("k", "").strip()
                    try:
                        likes_count = max(likes_count, int(float(clean_k) * 1000))
                    except Exception:
                        pass
                elif st.isdigit() and len(st) <= 5:
                    likes_count = max(likes_count, int(st))
        except Exception:
            pass

        if config.max_post_likes and likes_count > config.max_post_likes:
            add_log("DEBUG", f"Skipping mega post by {author} ({likes_count} likes > limit {config.max_post_likes})")
            return None

        if config.max_post_comments and comments_count > config.max_post_comments:
            add_log("DEBUG", f"Skipping crowded discussion by {author} ({comments_count} comments > limit {config.max_post_comments})")
            return None

        # Ensure the post has an accessible comment button
        c_btn = el.query_selector('div[aria-label*="comment" i][role="button"], div[role="button"]:has-text("Comment"), span:has-text("Comment")')
        if not c_btn:
            add_log("DEBUG", f"Skipping post by {author} - no accessible comment button found")
            return None

        # Extract actual post permalink if available
        post_permalink = None
        try:
            for p_a in el.query_selector_all('a[href]'):
                h = p_a.get_attribute("href") or ""
                if h.startswith("/"):
                    h = "https://www.facebook.com" + h
                if any(skip in h for skip in ['/people/', 'profile.php?id=', '/hashtag/', '/search/', 'ref=notif']):
                    continue
                if any(sub in h for sub in [
                    '/posts/', '/permalink', 'story_fbid=', 'fbid=', '/photo.php', '/photo/', '/photos/',
                    '/watch/', '/videos/', '/reel/', '/share/', 'story.php'
                ]) or ('/groups/' in h and any(k in h for k in ['/posts/', '/permalink', 'multi_permalinks='])):
                    post_permalink = h.split("&__cft__")[0].split("&__tn__")[0]
                    break
        except Exception:
            pass
        if not post_permalink and nav_url and "facebook.com" in nav_url and "/search/" not in nav_url:
            post_permalink = nav_url

        # Generate unique deterministic post hash based on canonical permalink or content
        unique_id = None
        if post_permalink and post_permalink != nav_url:
            for param in ["fbid=", "story_fbid=", "posts/", "reel/", "videos/"]:
                if param in post_permalink:
                    unique_id = post_permalink.split(param)[1].split("&")[0].split("/")[0].split("?")[0]
                    break
        if not unique_id:
            unique_id = hashlib.md5(f"{author}_{text_clean[:60]}".encode("utf-8")).hexdigest()[:16]
        post_hash = f"fb_{unique_id}"

        # Check if we already commented on this post ID or canonical URL
        if is_post_commented(post_hash, post_permalink):
            add_log("DEBUG", f"Skipping post {post_hash} - already commented in database")
            return None

        # Check if we already engaged this author within 24 hours (prevents commenting multiple times on same page/creator)
        if is_author_recently_commented(author, hours=24):
            add_log("DEBUG", f"Skipping post by {author} - author already engaged in past 24h")
            return None

        # Save to scanned discussions audit
        save_scanned_post(
            post_id=post_hash,
            author=author,
            content=text_clean[:300],
            matched_keyword=matched_kw,
            url=post_permalink,
            target_group=clean_target,
            status="scanned"
        )

        return {
            "post_id": post_hash,
            "author": author,
            "content": text_clean[:300],
            "matched_keyword": matched_kw,
            "target_group": clean_target,
            "url": post_permalink
        }

    def post_comment_to_discussion(
        self,
        target_group: str,
        post_data: Dict[str, Any],
        comment_text: str,
        image_path: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Posts an authentic, insightful comment under a matched Facebook group or search discussion.
        Supports human typing cadence, optional chart attachment, dialog modal handling, and anti-ban verification.
        """
        post_id = post_data.get("post_id", "unknown")
        author = post_data.get("author", "Trader")
        post_text = post_data.get("content", "")
        keyword = post_data.get("matched_keyword", "trading")
        nav_url = post_data.get("url")
        if nav_url in ("feed", "https://www.facebook.com/", "https://www.facebook.com"):
            nav_url = None

        # 1. Dry run simulation
        if dry_run:
            msg = f"[DRY RUN] Would comment on Facebook post by {author} in {target_group}: '{comment_text[:60]}...'"
            add_log("INFO", msg)
            record_comment(
                post_id=post_id,
                post_url=nav_url,
                post_author=author,
                post_text=post_text,
                comment_text=comment_text,
                target_group=target_group,
                matched_keyword=keyword,
                image_path=image_path,
                mode="dry_run",
                status="success"
            )
            return {"success": True, "mode": "dry_run", "message": msg}

        with self._lock:
            if not self.ensure_active():
                err = "Could not activate Facebook browser controller"
                add_log("ERROR", err)
                record_comment(post_id, nav_url, author, post_text, comment_text, target_group, keyword, image_path, "live", "failed", err)
                return {"success": False, "message": err}

            if not self.is_logged_in():
                err = "Not logged into Facebook."
                add_log("ERROR", err)
                record_comment(post_id, nav_url, author, post_text, comment_text, target_group, keyword, image_path, "live", "failed", err)
                return {"success": False, "message": err, "error_type": "NOT_LOGGED_IN"}

            try:
                # 2. Check if we need to navigate directly to the post's specific permalink
                if nav_url and nav_url.startswith("http"):
                    curr = self.page.url.split("?")[0].rstrip("/")
                    target_base = nav_url.split("?")[0].rstrip("/")
                    is_specific_post = any(sub in nav_url for sub in ['/posts/', '/permalink/', 'story_fbid=', '/photo.php', '/photo/', '/reel/'])
                    if is_specific_post and target_base not in curr:
                        add_log("INFO", f"Navigating directly to discussion permalink: {nav_url}")
                        self.page.goto(nav_url, timeout=35000, wait_until="domcontentloaded")
                        time.sleep(random.uniform(3.0, 4.5))
                        self._dismiss_cookie_and_privacy_banners()

                # 3. Locate the target post element & simulate natural human reading/engagement
                post_elements = self.page.query_selector_all('div[role="feed"] > div, div[role="article"], div[data-pagelet*="FeedUnit"]')
                idx = post_data.get("element_index", 0)
                target_el = post_elements[0] if (nav_url and is_specific_post and post_elements) else (post_elements[idx] if post_elements and idx < len(post_elements) else self.page)

                # Simulate human reading/dwell time and subtle scroll
                time.sleep(random.uniform(2.0, 3.5))
                try:
                    self.page.mouse.wheel(0, random.randint(180, 320))
                    time.sleep(random.uniform(1.2, 2.0))
                except Exception:
                    pass

                # Organic Engagement: Like the post 60% of the time (real humans like posts they comment on)
                if random.random() < 0.65:
                    try:
                        like_btn = target_el.query_selector('div[aria-label*="Like" i][role="button"], div[role="button"]:has-text("Like")')
                        if like_btn and like_btn.is_visible():
                            aria_l = (like_btn.get_attribute("aria-label") or "").lower()
                            if "unlike" not in aria_l and "remove" not in aria_l:
                                like_btn.click()
                                add_log("INFO", f"Engaged organically with post by {author} (Liked)")
                                time.sleep(random.uniform(1.2, 2.2))
                    except Exception:
                        pass

                # 4. Reveal comment modal/box if not visible
                btn_comment = target_el.query_selector('div[aria-label*="comment" i][role="button"], div[role="button"]:has-text("Comment"), span:has-text("Comment")')
                if btn_comment and btn_comment.is_visible():
                    btn_comment.scroll_into_view_if_needed()
                    time.sleep(0.5)
                    btn_comment.click()
                    time.sleep(random.uniform(2.5, 3.5))

                # Locate active comment box (Facebook focuses it inside the open post modal)
                active_handle = self.page.evaluate_handle("""() => {
                    const el = document.activeElement;
                    if (el && (el.getAttribute('role') === 'textbox' || el.getAttribute('contenteditable') === 'true')) {
                        return el;
                    }
                    return document.querySelector('div[role="dialog"] div[role="textbox"], div[role="dialog"] div[contenteditable="true"], div[aria-label*="Comment as" i][role="textbox"], div[role="textbox"][contenteditable="true"]');
                }""")
                comment_box = active_handle.as_element() if active_handle else None

                if not comment_box:
                    err = f"Could not locate comment text box under post by {author} in {target_group}"
                    add_log("WARN", err)
                    record_comment(post_id, nav_url, author, post_text, comment_text, target_group, keyword, image_path, "live", "failed", err)
                    return {"success": False, "message": err, "error_type": "COMMENT_BOX_NOT_FOUND"}

                # 4.5 In-DOM Duplicate Verification: Check if our account already posted a comment in this thread
                has_existing_comment = False
                # Restrict search strictly to comments container inside the post modal or article
                comments_container = None
                if target_el and target_el != self.page:
                    comments_container = target_el.query_selector('div[aria-label*="Comments" i], ul[role="list"], div[data-testid*="comment"]')
                if not comments_container:
                    comments_container = self.page.query_selector('div[role="dialog"] div[aria-label*="Comments" i], div[role="dialog"] ul[role="list"]')

                if comments_container:
                    comment_items = comments_container.query_selector_all('div[role="article"]')
                    for c_el in comment_items:
                        # Ensure it's a published comment, not an active input form
                        if c_el.query_selector('div[role="textbox"], div[contenteditable="true"]'):
                            continue
                        author_link = c_el.query_selector('a[role="link"]')
                        author_name = (author_link.inner_text() if author_link else "").strip().lower()
                        if "bright axis" in author_name:
                            has_existing_comment = True
                            break

                if has_existing_comment:
                    warn = f"Live thread check: Bright Axis already commented under post by {author}. Skipping duplicate submission."
                    add_log("INFO", f"🛡️ {warn}")
                    return {"success": False, "message": warn, "skipped": True}

                # 5. Focus & Type comment using human typing emulation
                add_log("INFO", f"Focusing and typing contextual comment for discussion by {author}...")
                comment_box.evaluate("el => el.focus()")
                comment_box.click(force=True)
                time.sleep(random.uniform(0.8, 1.4))
                self._human_type(comment_text)
                time.sleep(random.uniform(1.8, 2.8))

                # Find comment parent container (dialog or form)
                cont_handle = comment_box.evaluate_handle('el => el.closest("form") || el.closest("div[role=\'dialog\']") || el.closest("div[data-pagelet*=\'FeedUnit\']") || el.parentElement.parentElement.parentElement')
                cont_el = cont_handle.as_element() if cont_handle else None

                # 6. Attach image card to comment
                card_to_attach = image_path
                if not card_to_attach or not os.path.exists(card_to_attach):
                    try:
                        from .engine import engine
                        card_to_attach = engine._get_latest_market_card(target_group)
                    except Exception:
                        card_to_attach = None

                if card_to_attach and os.path.exists(card_to_attach) and config.attach_image:
                    file_input = cont_el.query_selector('input[type="file"]') if cont_el else None
                    if file_input:
                        try:
                            add_log("INFO", f"Attaching market card to comment: {os.path.basename(card_to_attach)}")
                            file_input.set_input_files(os.path.abspath(card_to_attach))
                            add_log("INFO", f"Market card uploaded. Waiting for Facebook image preview to render...")
                            time.sleep(random.uniform(5.0, 6.5))
                        except Exception as e_file:
                            add_log("WARN", f"File input attachment notice: {str(e_file)[:80]}")
                    else:
                        add_log("DEBUG", f"Post by {author} does not accept photo attachments in comments; proceeding with text comment.")

                # 7. Submit comment via Facebook's Post/Send button or Enter
                post_btn = None
                if cont_el:
                    post_btn = cont_el.query_selector('div[aria-label*="Post comment" i][role="button"], div[aria-label="Post comment"], div[aria-label*="Send" i][role="button"]')
                if not post_btn:
                    post_btn = self.page.query_selector('div[aria-label*="Post comment" i][role="button"], div[aria-label="Post comment"]')

                if post_btn and post_btn.is_visible():
                    add_log("INFO", f"Submitting comment via 'Post comment' button...")
                    post_btn.click(force=True)
                    time.sleep(random.uniform(4.5, 6.0))
                else:
                    add_log("INFO", f"Submitting comment via Enter key inside comment box...")
                    comment_box.evaluate("el => el.focus()")
                    comment_box.press("Enter")
                    time.sleep(random.uniform(4.5, 6.0))

                # 8. Check for restrictions or blocks
                body_snippet = self.page.inner_text("body").lower()[:3000]
                if (
                    "temporarily blocked" in body_snippet
                    or "limit how often you can post" in body_snippet
                    or "temporarily restricted" in body_snippet
                    or "misuse of this feature" in body_snippet
                ):
                    warn = "Facebook flagged activity: Temporary commenting block detected."
                    add_log("ERROR", f"🛑 {warn}")
                    record_comment(post_id, nav_url, author, post_text, comment_text, target_group, keyword, image_path, "live", "rate_limited", warn)
                    return {"success": False, "message": warn, "error_type": "RATE_LIMITED"}

                # 9. Extract direct comment permalink (with ?comment_id=...) to jump directly to our comment!
                resolved_comment_url = None
                try:
                    search_scope = cont_el or target_el or self.page

                    # Step A: Identify base post permalink (ignore generic feed or search pages)
                    base_post_url = None
                    page_u = self.page.url.split("&__cft__")[0].split("&__tn__")[0]
                    if any(p_sub in page_u for p_sub in ['/posts/', '/permalink', 'story_fbid', 'fbid=', '/photo', '/videos/', '/reel/', '/share/']) and not any(skip in page_u for skip in ['/search/', '/people/', 'profile.php', 'facebook.com/$']):
                        base_post_url = page_u
                    elif nav_url and "/search/" not in nav_url and any(p_sub in nav_url for p_sub in ['/posts/', '/permalink', 'story_fbid', 'fbid=', '/photo', '/videos/', '/reel/', '/share/']):
                        base_post_url = nav_url
                    else:
                        # Inspect post container links for canonical post URL
                        for a in search_scope.query_selector_all('a[href]'):
                            h = a.get_attribute("href") or ""
                            if h.startswith("/"):
                                h = "https://www.facebook.com" + h
                            if any(skip in h for skip in ['/people/', 'profile.php?id=', '/hashtag/', '/search/', 'ref=notif']):
                                continue
                            if any(p_sub in h for p_sub in ['/posts/', '/permalink', 'story_fbid=', 'fbid=', '/photo', '/videos/', '/reel/', '/share/']):
                                base_post_url = h.split("&__cft__")[0].split("&__tn__")[0]
                                break

                    # Step B: Scan for the exact comment_id to deep-link directly to the comment
                    # Brief breather for Facebook DOM to attach comment timestamp anchor
                    time.sleep(random.uniform(2.5, 3.5))
                    extracted_cid = None
                    full_comment_link = None

                    # Check newly created comment elements in search_scope and page
                    candidate_anchors = search_scope.query_selector_all('a[href*="comment_id="], a[href*="reply_comment_id="]')
                    if not candidate_anchors:
                        candidate_anchors = self.page.query_selector_all('div[role="dialog"] a[href*="comment_id="], div[role="article"] a[href*="comment_id="]')

                    for a in reversed(candidate_anchors):
                        h = a.get_attribute("href") or ""
                        if not h or any(skip in h for skip in ['/people/', 'profile.php?id=', 'notif_id=', 'notif_t=', 'ref=notif']):
                            continue
                        if h.startswith("/"):
                            h = "https://www.facebook.com" + h
                        clean_h = h.split("&__cft__")[0].split("&__tn__")[0]

                        # Check if link has full post permalink + comment_id
                        if any(p_sub in clean_h for p_sub in ['/posts/', '/permalink', 'story_fbid', 'fbid=', '/photo', '/videos/', '/reel/', '/share/']):
                            full_comment_link = clean_h
                            break

                        # Otherwise extract raw numeric comment_id
                        cid_match = re.search(r'comment_id=(\d+)', clean_h)
                        if cid_match:
                            extracted_cid = cid_match.group(1)
                            break

                    # Step C: Synthesize the direct comment permalink
                    if full_comment_link:
                        resolved_comment_url = full_comment_link
                    elif base_post_url and extracted_cid:
                        sep = "&" if "?" in base_post_url else "?"
                        resolved_comment_url = f"{base_post_url}{sep}comment_id={extracted_cid}"
                    elif base_post_url:
                        # Fallback to direct post permalink if comment_id couldn't be parsed
                        resolved_comment_url = base_post_url

                except Exception as e_url:
                    add_log("DEBUG", f"Notice during comment link resolution: {str(e_url)[:80]}")

                final_url = resolved_comment_url if (resolved_comment_url and "/search/" not in resolved_comment_url) else None

                add_log("SUCCESS", f"✅ Successfully commented on Facebook post by {author} in {target_group}!")
                record_comment(post_id, final_url, author, post_text, comment_text, target_group, keyword, image_path, "live", "success")
                return {"success": True, "post_id": post_id, "url": final_url}

            except Exception as ex:
                err = f"Exception during Facebook commenting: {str(ex)[:150]}"
                add_log("ERROR", err)
                record_comment(post_id, nav_url, author, post_text, comment_text, target_group, keyword, image_path, "live", "failed", err)
                return {"success": False, "message": err}


controller = FacebookBrowserController()
