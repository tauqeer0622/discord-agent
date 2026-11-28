import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reddit_engine.engine import engine


def main():
    print("=" * 60)
    print("  Reddit BR Axis Engine: Discussion Commenting Test")
    print("=" * 60)

    sample_post = "Looking at SPY and QQQ technical analysis for tomorrow. Volatility has been wild. Are you watching the 4H support levels or waiting for the daily close?"
    author = "TradingTester99"
    keyword = "SPY trading"
    target_sub = "stocks"

    print(f"Target Subreddit: r/{target_sub}")
    print(f"Target Discussion Author: u/{author}")
    print(f"Target Keyword: {keyword}")
    print(f"Discussion Snippet: \"{sample_post}\"")
    print("\nExecuting dry run test...")

    res = engine.comment_single_discussion(
        target_subreddit=target_sub,
        post_text=sample_post,
        author=author,
        keyword=keyword,
        dry_run=True
    )
    print("\nResult:", res)


if __name__ == "__main__":
    main()
