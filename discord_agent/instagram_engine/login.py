import os
import sys
import time
import shutil
import sqlite3
import tempfile
import subprocess

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from instagram_engine.config import config
from instagram_engine.database import add_log

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def find_chrome() -> str:
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    return "chrome"


def check_instagram_cookies(data_dir: str):
    cookie_path = os.path.join(data_dir, "Default", "Network", "Cookies")
    if not os.path.exists(cookie_path):
        return False, []

    tmp_path = os.path.join(tempfile.gettempdir(), f"ig_cookies_{os.getpid()}.db")
    try:
        shutil.copyfile(cookie_path, tmp_path)
        conn = sqlite3.connect(tmp_path)
        c = conn.cursor()
        c.execute("SELECT name FROM cookies WHERE host_key LIKE '%instagram%' AND name IN ('sessionid', 'ds_user_id')")
        names = list(set(r[0] for r in c.fetchall()))
        conn.close()
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        return len(names) > 0, names
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False, []


def main():
    print("=" * 65)
    print("  📸 Instagram Genuine Chrome Login Helper")
    print("=" * 65)
    print()

    chrome_bin = find_chrome()
    data_dir = config.browser_data_dir
    os.makedirs(data_dir, exist_ok=True)

    print(f"[*] Chrome executable: {chrome_bin}")
    print(f"[*] Target session profile: {data_dir}")

    for lock_name in ("SingletonLock", "SingletonCookie", "SingletonSocket", "lockfile"):
        lock_path = os.path.join(data_dir, lock_name)
        if os.path.exists(lock_path):
            try:
                os.remove(lock_path)
            except Exception:
                pass

    print("[*] Launching native Google Chrome (zero automation flags / zero bot detection)...")

    cmd = [
        chrome_bin,
        f"--user-data-dir={data_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "https://www.instagram.com/accounts/login/"
    ]

    try:
        proc = subprocess.Popen(cmd)
    except Exception as e:
        print(f"❌ Failed to launch Chrome: {e}")
        return

    print()
    print("-----------------------------------------------------------------")
    print("  INSTRUCTIONS:")
    print("  1. Log into your Instagram account in the opened Chrome window.")
    print("  2. Complete any 2FA security codes or SMS/Email prompts.")
    print("  3. Make sure you can see your Instagram home feed.")
    print("  4. Once you are logged in and see your feed, CLOSE the Chrome window.")
    print("-----------------------------------------------------------------")
    print()
    print("[*] Waiting for you to log in and close the browser window...")

    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\n[*] Interrupted by user.")

    # Wait 1.5s for Chrome to flush SQLite writes to disk
    time.sleep(1.5)

    has_auth, tokens = check_instagram_cookies(data_dir)
    if has_auth:
        print("\n" + "=" * 65)
        print(f"  ✅ SUCCESS: Authenticated Instagram session verified! (found: {', '.join(tokens)})")
        print(f"  Cookies and session tokens permanently saved in {data_dir}")
        print("=" * 65)
        add_log("SUCCESS", f"Instagram authenticated session verified successfully ({', '.join(tokens)}).")
        print("\nYou can now start the Instagram engine from the dashboard or main.py!")
    else:
        print("\n⚠️ Note: Could not detect 'sessionid' or 'ds_user_id' in browser cookies.")
        print("   If you completed login, restart login_instagram.bat or verify your credentials.")


if __name__ == "__main__":
    main()
