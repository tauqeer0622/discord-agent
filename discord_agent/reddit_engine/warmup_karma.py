"""
warmup_karma.py - Interactive Reddit Account Karma Warm-Up Helper
Assists in safely warming up new/low-karma Reddit accounts
to build 20-50+ comment karma on friendly, low-restriction subreddits,
clearing Reddit's automated platform filter (CQS) and AutoModerator barriers.
"""

import os
import sys
import time
import re

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reddit_engine.browser_controller import controller
from reddit_engine.config import config
from reddit_engine.database import add_log


RECOMMENDED_SUBREDDITS = [
    {
        "key": "1",
        "name": "r/AskReddit (Rising)",
        "url": "https://www.reddit.com/r/AskReddit/rising/",
        "tip": "Answer simple open-ended questions early. Rising threads give the fastest upvotes."
    },
    {
        "key": "2",
        "name": "r/CasualConversation (Hot)",
        "url": "https://www.reddit.com/r/CasualConversation/hot/",
        "tip": "Very friendly, positive community. Share relatable, kind, or encouraging thoughts."
    },
    {
        "key": "3",
        "name": "r/NoStupidQuestions (Rising)",
        "url": "https://www.reddit.com/r/NoStupidQuestions/rising/",
        "tip": "Helpful, straightforward factual or practical answers earn instant positive karma."
    },
    {
        "key": "4",
        "name": "r/mildlyinteresting (Hot)",
        "url": "https://www.reddit.com/r/mildlyinteresting/hot/",
        "tip": "Casual observations or appreciative comments on interesting photos."
    },
    {
        "key": "5",
        "name": "r/careerguidance (Hot)",
        "url": "https://www.reddit.com/r/careerguidance/hot/",
        "tip": "Encouraging job-search advice or empathy for people struggling with applications."
    }
]


def check_karma_in_browser() -> dict:
    """Reads username and karma numbers directly from Reddit UI or user profile page."""
    try:
        data = controller.page.evaluate("""() => {
            let username = '';
            let commentKarma = '0';
            let postKarma = '0';

            // Check user drawer or top right avatar
            const userLink = document.querySelector('a[href^="/user/"]');
            if (userLink) {
                const match = userLink.getAttribute('href').match(/\\/user\\/([^\\/]+)/);
                if (match) username = match[1];
            }

            // Check faceplate or karma elements
            const karmaElements = document.querySelectorAll('[data-testid="karma"], [aria-label*="karma"], faceplate-number');
            const foundNumbers = [];
            for (const el of karmaElements) {
                const txt = el.innerText || el.getAttribute('number') || '';
                if (txt.trim()) foundNumbers.push(txt.trim());
            }

            return { username, karmaStats: foundNumbers };
        }""")
        return data or {}
    except Exception:
        return {}


def print_banner():
    print()
    print("=" * 68)
    print("  🚀 REDDIT ACCOUNT KARMA WARM-UP ASSISTANT")
    print("=" * 68)
    print("  Goal: Build 20–50 authentic comment karma on low-restriction subreddits.")
    print("  This permanently lifts Reddit's automated filter (CQS) quarantine.")
    print("=" * 68)
    print()


def print_tips():
    print("💡 PRO TIPS FOR FAST, SAFE KARMA:")
    print("  • Sort by 'Rising': Answering before a post hits the front page gets 80% more upvotes.")
    print("  • Keep it genuine: 1–2 sentences of honest, friendly, or funny personal experience.")
    print("  • Zero promotion: Never post links, product names, or sales language during warm-up.")
    print("  • Pace yourself: Leaving 3–5 comments per session across 2 days is the sweet spot.")
    print("-" * 68)
    print()


def main():
    print_banner()
    print("[*] Launching visual Chrome browser with your authenticated Reddit profile...")

    if not controller.start(headless=False):
        print("❌ Could not launch browser. Ensure Chrome and Playwright are properly set up.")
        return

    print("[*] Verifying Reddit session...")
    try:
        controller.page.goto("https://www.reddit.com/", timeout=40000, wait_until="domcontentloaded")
        time.sleep(3)
    except Exception as e:
        print(f"Notice: {e}")

    if not controller.is_logged_in():
        print("⚠️ Not logged into Reddit yet.")
        print("Opening login page. Please log in first in the Chrome window...")
        controller.page.goto("https://www.reddit.com/login", timeout=40000)
        input("\n👉 Once you are logged in and see your Reddit feed, press ENTER here to continue: ")

    print("✅ Authenticated Reddit session verified!")
    print()
    print_tips()

    while True:
        print("\nCHOOSE A WARM-UP SUBREDDIT TO VISIT:")
        for item in RECOMMENDED_SUBREDDITS:
            print(f"  [{item['key']}] {item['name']}")
            print(f"      Tip: {item['tip']}")
        print("  [P] View your Reddit Profile (check comments & karma)")
        print("  [Q] Save Session & Exit")
        print()

        choice = input("👉 Enter your choice [1-5, P, Q]: ").strip().upper()

        if choice == "Q":
            print("\n[*] Saving profile session and closing browser...")
            break
        elif choice == "P":
            print("\n[*] Navigating to your Reddit profile comments...")
            try:
                user_handle = (getattr(config, "reddit_username", "") or "").strip().lstrip("u/")
                profile_url = f"https://www.reddit.com/user/{user_handle}/comments/" if user_handle else "https://www.reddit.com/settings/profile"
                controller.page.goto(profile_url, timeout=35000)
            except Exception as e:
                print(f"Notice: {e}")
            input("\n👉 Check your profile in Chrome. Press ENTER to return to menu: ")
        else:
            selected = next((s for s in RECOMMENDED_SUBREDDITS if s["key"] == choice), None)
            if selected:
                print(f"\n[*] Navigating to {selected['name']}...")
                print(f"    URL: {selected['url']}")
                print(f"    💡 Tip: {selected['tip']}")
                try:
                    controller.page.goto(selected["url"], timeout=40000, wait_until="domcontentloaded")
                except Exception as e:
                    print(f"Notice: {e}")
                print()
                print("-----------------------------------------------------------------")
                print("  CHROME IS OPEN: Browse and leave 1-2 friendly, authentic comments.")
                print("  When you are done with this batch, press ENTER below.")
                print("-----------------------------------------------------------------")
                input("\n👉 Press ENTER when you want to return to the Warm-Up menu: ")
            else:
                print("Invalid option. Please choose 1, 2, 3, 4, 5, P, or Q.")

    controller.stop()
    print("\n✅ Session closed cleanly. All cookies and warm-up activity saved.")


if __name__ == "__main__":
    main()

