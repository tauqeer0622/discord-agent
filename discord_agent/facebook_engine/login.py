import os
import sys
import time

# Reconfigure stdout/stderr to UTF-8 on Windows consoles to prevent emoji encoding crashes
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Ensure package path is resolved
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from facebook_engine.browser_controller import controller
from facebook_engine.database import add_log


def main():
    print("=" * 60)
    print("  Facebook Engine: Interactive Login & Checkpoint Helper")
    print("=" * 60)
    print()
    print("[*] Launching visual Google Chrome window...")
    print("[*] Please log into your Facebook account in the opened browser.")
    print("[*] Complete any 2FA security codes or checkpoint prompts.")
    print("[*] Your session cookies and login tokens will be permanently")
    print("    saved in ./browser_data for hands-free autonomous posting.")
    print()

    # Always launch visual Chrome for interactive human login
    if not controller.start(headless=False):
        print("❌ Failed to start browser. Please check Chrome/Chromium installation.")
        return

    try:
        controller.page.goto("https://www.facebook.com/", timeout=35000)
    except Exception as e:
        print(f"Notice during navigation: {e}")

    print("[*] Waiting for you to complete login in the browser window...")
    print("    (You have 5 minutes. Take your time to complete 2FA or SMS codes).")
    print()

    start_time = time.time()
    logged_in = False

    while time.time() - start_time < 300:
        time.sleep(3)
        if controller.is_logged_in():
            logged_in = True
            break

    if logged_in:
        print("=" * 60)
        print("  ✅ SUCCESS: Successfully logged into Facebook!")
        print("  Session preserved in ./facebook_engine/browser_data")
        print("=" * 60)
        add_log("SUCCESS", "Interactive Facebook login completed successfully.")
    else:
        print("⚠️ Login timeout or not detected. Please verify your credentials and try again.")

    time.sleep(2)
    controller.stop()


if __name__ == "__main__":
    main()
