import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from instagram_engine.engine import engine


def main():
    print("=" * 60)
    print("  Instagram BR Axis Engine: Discussion Commenting Test")
    print("=" * 60)

    sample_caption = "SPY daily chart testing key support zone at 580. Volume delta looking positive into the close. Watch the 4H breakout."
    author = "tradingview"
    tag = "trading"
    sample_url = "https://www.instagram.com/reel/sample_trading_reel/"

    print(f"Target Reel/Post URL: {sample_url}")
    print(f"Target Creator: @{author}")
    print(f"Target Hashtag: #{tag}")
    print(f"Caption Snippet: \"{sample_caption}\"")
    print("\nExecuting dry run test...")

    res = engine.comment_single_discussion(
        reel_url=sample_url,
        caption=sample_caption,
        author=author,
        tag=tag,
        dry_run=True
    )
    print("\nResult:", res)


if __name__ == "__main__":
    main()
