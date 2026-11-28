import os
import sys
import time
import threading

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reddit_engine.browser_controller import controller
from reddit_engine.database import add_log


def main():
    print("=" * 65)
    print("  🔴 Reddit Interactive Login Helper")
    print("=" * 65)
    print()
    print("[*] Launching visual Google Chrome window...")

    if not controller.start(headless=False):
        print("❌ Failed to start browser. Please check Chrome/Playwright installation.")
        return

    try:
        controller.page.goto("https://www.reddit.com/login", timeout=45000)
    except Exception as e:
        print(f"Notice: {e}")

    print()
    print("-----------------------------------------------------------------")
    print("  INSTRUCTIONS:")
    print("  1. Log into your Reddit account in the opened Chrome window.")
    print("  2. Complete any 2FA or email confirmation prompts.")
    print("  3. Make sure you can see your Reddit home feed.")
    print("  4. The browser will STAY OPEN. Take as much time as you need!")
    print("  5. When you are finished, press ENTER here (or close the browser).")
    print("-----------------------------------------------------------------")
    print()

    stop_event = threading.Event()

    def wait_for_enter():
        try:
            input("\n👉 Press ENTER here once you have finished logging in: \n")
        except Exception:
            pass
        stop_event.set()

    input_thread = threading.Thread(target=wait_for_enter, daemon=True)
    input_thread.start()

    logged_in_notified = False

    while not stop_event.is_set():
        try:
            if not controller.is_alive():
                print("\n[*] Browser was closed by user.")
                break

            if not logged_in_notified and controller.is_logged_in():
                logged_in_notified = True
                print("\n" + "=" * 65)
                print("  ✅ SUCCESS: Authenticated Reddit session verified!")
                print("  Cookies and tokens are saved in ./reddit_engine/browser_data")
                print("=" * 65)
                add_log("SUCCESS", "Interactive Reddit login completed successfully.")
                print("Press ENTER to finish: ")

            time.sleep(2)
        except KeyboardInterrupt:
            break

    print("\n[*] Saving session and closing browser...")
    try:
        controller.stop()
    except Exception:
        pass
    time.sleep(0.5)
    print("[*] Done! You can now start the automation.")


if __name__ == "__main__":
    main()
