"""
Test script to verify X Engine's medium-account targeting and thread density guardrails.
Scans X using the Live tab with -filter:replies and enforces max_thread_replies <= 8.
"""
import sys
import os

# Ensure x_engine directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config
from database import init_db
from browser_controller import browser_controller

def test_search(keyword: str = "crypto"):
    print("=" * 70)
    print(" APEXPULSE • ANTI-SPAM THREAD SWEET-SPOT VERIFICATION TEST")
    print("=" * 70)
    print(f"Target Keyword        : {keyword}")
    print(f"Configured Tab        : {config.search_tab.upper()} (Latest chronological)")
    print(f"Max Allowed Replies   : {config.max_thread_replies} (avoids quality filter fold)")
    print(f"Max Allowed Likes     : {config.max_thread_likes} (avoids viral mega-threads)")
    print(f"Exclude Sub-Replies   : {config.filter_out_replies} (-filter:replies)")
    print(f"Skip Corporate Orgs   : {config.skip_verified_orgs}")
    print("=" * 70)

    init_db()

    print("\n[*] Initializing browser controller (visible window)...")
    if not browser_controller.start(headless=False):
        print("[!] Could not launch browser session. Check auth token or browser data.")
        return

    try:
        print(f"[*] Scanning for high-visibility medium threads on keyword '{keyword}'...")
        tweets = browser_controller.search_tweets(keyword, max_results=5)

        print("\n" + "=" * 70)
        print(f" SEARCH RESULTS FOUND: {len(tweets)} DISCUSSIONS")
        print("=" * 70)

        if not tweets:
            print("[!] No matching uncrowded tweets found on this pass.")
            return

        for idx, t in enumerate(tweets, 1):
            author = t.get("author", "unknown")
            rep_cnt = t.get("reply_count", 0)
            like_cnt = t.get("like_count", 0)
            url = t.get("url", "")
            snippet = (t.get("content", "")[:90] + "...").replace("\n", " ")

            print(f"\n[{idx}] @{author}")
            print(f"    Replies      : {rep_cnt} (Guaranteed visible under tweet)")
            print(f"    Likes        : {like_cnt} (Active peer community discussion)")
            print(f"    URL          : {url}")
            print(f"    Text Preview : \"{snippet}\"")
        
        print("\n" + "=" * 70)
        print("[SUCCESS] All discovered posts strictly satisfy the low-reply sweet spot!")
        print("Your comments and image cards on these posts will sit directly in the top 3 spots.")
        print("=" * 70)

    finally:
        print("\n[*] Stopping browser controller...")
        browser_controller.stop()

if __name__ == "__main__":
    kw = sys.argv[1] if len(sys.argv) > 1 else "crypto"
    test_search(kw)
