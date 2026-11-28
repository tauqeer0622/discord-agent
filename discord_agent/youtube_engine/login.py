import os
import sys
import time
import subprocess
import shutil

# Reconfigure stdout/stderr to UTF-8 on Windows consoles to prevent emoji encoding crashes
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Ensure package path is resolved
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from youtube_engine.config import config
from youtube_engine.browser_controller import controller
from youtube_engine.database import add_log


def find_system_chrome() -> str:
    """Finds the native Google Chrome or Edge executable on Windows."""
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return ""


def cleanup_profile_locks(data_dir: str):
    """Purges stale lock files before launching browser."""
    if not os.path.exists(data_dir):
        return
    lock_files = ["lockfile", "SingletonLock", "SingletonCookie", "SingletonSocket"]
    for root in [data_dir, os.path.join(data_dir, "Default")]:
        if not os.path.exists(root):
            continue
        for lf in lock_files:
            lp = os.path.join(root, lf)
            if os.path.exists(lp):
                try:
                    os.remove(lp)
                except Exception:
                    pass


def main():
    print("=" * 65)
    print("  YouTube Engine: Native Chrome Login Helper (Bypass Bot Check)")
    print("=" * 65)
    print()

    chrome_exe = find_system_chrome()
    if not chrome_exe:
        print("[ERROR] Google Chrome was not found on standard Windows paths.")
        print("        Please ensure Google Chrome is installed on this machine.")
        return

    profile_dir = os.path.abspath(config.browser_data_dir)
    os.makedirs(profile_dir, exist_ok=True)
    cleanup_profile_locks(profile_dir)

    print(f"[*] Found native browser: {chrome_exe}")
    print(f"[*] Target profile dir:   {profile_dir}")
    print()
    print("[*] Launching native Google Chrome directly...")
    print("    NOTE: By launching Chrome directly (outside automation/Playwright),")
    print("    Google's 'browser or app may not be secure' bot-block is completely BYPASSED.")
    print()

    login_url = "https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fwww.youtube.com%2F"

    cmd = [
        chrome_exe,
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        login_url,
    ]

    try:
        proc = subprocess.Popen(cmd)
    except Exception as exc:
        print(f"[ERROR] Failed to start Chrome process: {exc}")
        return

    print("=" * 65)
    print("  INSTRUCTIONS:")
    print("  1. The official Google Chrome window is now open on your screen.")
    print("  2. Type in your Google Email and Password.")
    print("  3. Complete any 2FA, SMS code, or on-device approval.")
    print("  4. Once you are successfully redirected to YouTube:")
    print("     -> Either CLOSE that Chrome window, OR")
    print("     -> Come back here and PRESS [ENTER].")
    print("=" * 65)
    print()

    try:
        # Wait until user presses enter or the Chrome process exits
        while True:
            poll = proc.poll()
            if poll is not None:
                print("[*] Chrome window closed by user.")
                break

            # Check if user pressed enter in terminal (non-blocking prompt using timeout)
            # Standard input wait with reminder
            user_in = input("Press [ENTER] here once you have finished logging in: ")
            break
    except KeyboardInterrupt:
        print("\n[*] Login interrupted by user.")
    finally:
        # Ensure process is closed so locks are released for Playwright engine
        try:
            if proc.poll() is None:
                proc.terminate()
                time.sleep(1)
        except Exception:
            pass

    cleanup_profile_locks(profile_dir)

    print()
    print("[*] Verifying YouTube session in saved profile...")
    time.sleep(2)

    try:
        if controller.is_logged_in():
            print("=" * 65)
            print("  ✅ SUCCESS: YouTube login verified and saved!")
            print(f"  Session profile: {profile_dir}")
            print("  The autonomous engine will now post using this account.")
            print("=" * 65)
            add_log("SUCCESS", "Interactive YouTube login completed and verified.")
        else:
            print("=" * 65)
            print("  ⚠️  Notice: The browser profile has been updated.")
            print("  If you completed login, your cookies are stored.")
            print("  You can now test running: test_youtube.bat")
            print("=" * 65)
    except Exception as e:
        print(f"[*] Verification note: {e}")
        print("    Profile saved. You can proceed to test with test_youtube.bat.")

    try:
        controller.close()
    except Exception:
        pass

    print()
    print("[*] Done.")


if __name__ == "__main__":
    main()

