"""
test_post.py - Interactive CLI Test for YouTube Engine & SpikeSignals Promo

Usage:
  python discord_agent/youtube_engine/test_post.py --dry-run
  python discord_agent/youtube_engine/test_post.py --channel @TopstepOfficial --dry-run
"""

import os
import sys
import argparse
import time

# Reconfigure console encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from youtube_engine.config import config
from youtube_engine.browser_controller import controller
from youtube_engine.comment_generator import generator


def main():
    parser = argparse.ArgumentParser(description="Test YouTube Live Stream & SpikeSignals Promo")
    parser.add_argument("--channel", type=str, default=None, help="Target channel handle to test (e.g. @TopstepOfficial)")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Simulate without actually submitting message")
    parser.add_argument("--live", action="store_true", help="Submit a real live chat message (requires logged in profile)")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless mode")
    args = parser.parse_args()

    is_dry_run = not args.live

    print("=" * 65)
    print("  🔴 YouTube Engine: Live Chat & SpikeSignals Promo Test")
    print("=" * 65)
    print(f"Mode: {'DRY-RUN (Simulated)' if is_dry_run else 'LIVE SUBMISSION'}")
    print(f"Browser: {'Headless' if args.headless else 'Visual Desktop'}")

    channels_to_test = [args.channel] if args.channel else config.target_channels
    print(f"Target Channels ({len(channels_to_test)}): {', '.join(channels_to_test[:5])}...")
    print()

    print("[*] Launching browser session...")
    if not controller.start(headless=args.headless):
        print("❌ Failed to launch browser controller.")
        return

    print("[*] Checking login state...")
    logged_in = controller.is_logged_in()
    print(f"Login Status: {'✅ Logged in' if logged_in else '⚠️ Not logged in (run login_youtube.bat to authenticate)'}")
    print()

    found_live = False
    for ch in channels_to_test:
        print(f"[*] Checking live status for: {ch} ...")
        stream_data = controller.check_channel_live(ch)
        if stream_data:
            found_live = True
            video_id = stream_data["video_id"]
            stream_title = stream_data["stream_title"]
            ch_name = stream_data.get("channel_name", ch)
            print()
            print("=" * 65)
            print(f"  🔴 ACTIVE LIVE STREAM DETECTED!")
            print(f"  Channel:  {ch_name} ({ch})")
            print(f"  Title:    {stream_title}")
            print(f"  Video ID: {video_id}")
            print(f"  URL:      {stream_data['stream_url']}")
            print("=" * 65)

            # Read recent chat
            print("[*] Reading live chat room...")
            recent_chat = controller.get_recent_chat_messages(limit=5)
            if recent_chat:
                print("Recent viewer chat in room:")
                for m in recent_chat:
                    print(f"  💬 {m}")
            else:
                print("  (No recent messages read yet)")

            # Generate promo
            print()
            print("[*] Generating SpikeSignals high-visibility promotional message...")
            promo = generator.generate_live_chat(
                stream_title=stream_title,
                channel_name=ch_name,
                recent_chat_messages=recent_chat
            )
            print(f"  👉 Generated: {promo}")
            print()

            # Post or dry run
            if is_dry_run:
                print("[DRY RUN] Simulating post into #chatframe (no message sent)...")
                res = controller.post_live_chat_message(promo, dry_run=True)
                print(f"Result: {res}")
            else:
                print("[LIVE] Posting promo into live chatroom...")
                res = controller.post_live_chat_message(promo, dry_run=False)
                print(f"Result: {res}")
            break

    if not found_live:
        print()
        print("ℹ️ None of the checked channels are currently broadcasting live.")
        print("Simulating sample stream context for preview:")
        sample_title = "Live Day Trading NQ Futures - New York Market Open"
        sample_promo = generator.generate_live_chat(sample_title, "TopstepTV")
        print(f"Sample SpikeSignals Promo: {sample_promo}")

    print()
    print("=" * 65)
    print("Test complete. Closing browser session.")
    print("=" * 65)
    controller.close()


if __name__ == "__main__":
    main()

