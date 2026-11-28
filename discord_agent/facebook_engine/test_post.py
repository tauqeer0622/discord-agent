import os
import sys
import argparse

# Reconfigure stdout/stderr to UTF-8 on Windows consoles to prevent emoji encoding crashes
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Resolve package paths
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from facebook_engine.config import config
from facebook_engine.browser_controller import controller
from facebook_engine.engine import engine


def main():
    parser = argparse.ArgumentParser(description="Test Facebook Discussion Comment")
    parser.add_argument("--group", type=str, default="feed", help="Target Facebook group URL/ID or 'feed' (default: 'feed')")
    parser.add_argument("--dry-run", action="store_true", help="Simulate comment without submitting")
    parser.add_argument("--keyword", type=str, default="bitcoin", help="Keyword to match in discussion")
    parser.add_argument("--post", action="store_true", help="(Disabled) Standalone feed posts are handled by Marketing Team")
    args = parser.parse_args()

    print("=" * 60)
    print("  Facebook Engine Test (Comments Mode)")
    print("=" * 60)
    print(f"Target Destination: {args.group}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE SUBMISSION'}")

    if args.post:
        print("ℹ️ Standalone feed posts are disabled in the automation engine and handled manually by the Marketing Team.")
        print("Redirecting to discussion comment test with attached market card...")

    sample_text = "What is everyone's outlook on Bitcoin after breaking above 65k? Are we going to see a retest of support?"
    sample_author = "CryptoTrader"
    print(f"Sample Discussion: '{sample_text}' (Author: {sample_author}, Keyword: {args.keyword})")
    res = engine.comment_single_discussion(
        target_group=args.group,
        post_text=sample_text,
        author=sample_author,
        keyword=args.keyword,
        dry_run=args.dry_run
    )

    print()
    print("=" * 60)
    print(f"Result: {res}")
    print("=" * 60)
    controller.stop()


if __name__ == "__main__":
    main()
