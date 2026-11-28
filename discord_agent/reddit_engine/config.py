import os
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
_local_env = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_local_env):
    load_dotenv(_local_env)
_parent_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_parent_env):
    load_dotenv(_parent_env)


class RedditConfig(BaseModel):
    # Reddit Account & Authentication
    reddit_username: Optional[str] = Field(default_factory=lambda: os.getenv("REDDIT_USERNAME", ""))
    reddit_password: Optional[str] = Field(default_factory=lambda: os.getenv("REDDIT_PASSWORD", ""))

    # Target Subreddits for Financial & Trading Discussions
    target_subreddits_raw: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_SUBREDDITS",
            "wallstreetbets, stocks, investing, Daytrading, CryptoCurrency, options, Forex, StockMarket, swingtrading, TechnicalAnalysis, Bitcoin"
        )
    )

    # Positive Keywords: Target Trading, Crypto, Equities, Forex, Technical Analysis
    target_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_TARGET_KEYWORDS",
            "SPY trading, QQQ technical analysis, Nasdaq chart analysis, bitcoin trading, crypto technical analysis, ethereum trading, EURUSD forex, GBPUSD trading, XAUUSD gold trading, S&P 500 futures, price action trading, options flow, market structure, support and resistance, day trading, swing trading, order flow"
        )
    )

    # Negative Keywords: Spam, fake coins, whatsapp groups, recovery scams
    negative_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_NEGATIVE_KEYWORDS",
            "airdrop, giveaway, free coins, dm me for signals, whatsapp group, presale, claim free, 100x gem, downloader, firestick, iptv, sky glass, codes, apk, nifty, nifty50, banknifty, sensex, sebi, bse, zerodha, groww, angelone, dhan, finnifty, recovery, binary options"
        )
    )

    # Thread Density & Engagement Controls
    max_thread_comments: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_MAX_THREAD_COMMENTS", "40"))  # Avoid saturated threads
    )
    min_thread_upvotes: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_MIN_THREAD_UPVOTES", "0"))
    )
    max_thread_upvotes: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_MAX_THREAD_UPVOTES", "1500"))
    )

    # Brand & Product Identity: BR Axis
    company_name: str = Field(default_factory=lambda: os.getenv("COMPANY_NAME", "BR Axis"))
    company_one_liner: str = Field(
        default_factory=lambda: os.getenv(
            "COMPANY_ONE_LINER",
            "Next-gen crypto and equities analytics platform providing real-time on-chain flows and automated market signals."
        )
    )
    company_url: str = Field(
        default_factory=lambda: os.getenv("COMPANY_URL", "https://x.com/tauqeer0622")
    )

    # Autonomous Commenting Limits & Human Cadence Pacing
    daily_comment_limit: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_DAILY_COMMENT_LIMIT", "10"))
    )
    min_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_MIN_DELAY_SECONDS", "300"))  # 5 mins safe pacing
    )
    max_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_MAX_DELAY_SECONDS", "600"))  # 10 mins safe pacing
    )

    # Session Batching (Mimics natural human work bursts and rest intervals)
    session_comments_limit: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_SESSION_COMMENTS_LIMIT", "2"))
    )
    session_cooldown_seconds: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_SESSION_COOLDOWN_SECONDS", "2700"))  # 45 mins
    )
    rest_schedule_enabled: bool = Field(
        default_factory=lambda: os.getenv("REST_SCHEDULE_ENABLED", "true").lower() in ("true", "1", "yes")
    )
    rest_blocks_raw: str = Field(
        default_factory=lambda: os.getenv("REST_BLOCKS", "01:00-05:00,08:00-12:00")
    )

    # Operating Mode: "comments"
    engine_mode: str = Field(
        default_factory=lambda: os.getenv("REDDIT_ENGINE_MODE", "comments")
    )

    # Safety & Warm-Up Phase
    warmup_mode: bool = Field(
        default_factory=lambda: os.getenv("REDDIT_WARMUP_MODE", "true").lower() in ("true", "1", "yes")
    )
    circuit_breaker_enabled: bool = Field(
        default_factory=lambda: os.getenv("REDDIT_CIRCUIT_BREAKER", "true").lower() in ("true", "1", "yes")
    )

    # Human-in-the-Loop Review Queue (Optional, default False for direct autonomous commenting)
    reddit_require_approval: bool = Field(
        default_factory=lambda: os.getenv("REDDIT_REQUIRE_APPROVAL", "false").lower() in ("true", "1", "yes")
    )
    draft_expiry_hours: int = Field(
        default_factory=lambda: int(os.getenv("DRAFT_EXPIRY_HOURS", "8"))
    )
    draft_queue_limit: int = Field(
        default_factory=lambda: int(os.getenv("DRAFT_QUEUE_LIMIT", "10"))
    )

    # Optional OpenAI API Key (for dynamic AI comments if USE_AI_COMMENTS=true)
    openai_api_key: Optional[str] = Field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", "")
    )

    # Operational Flags
    dry_run: bool = Field(
        default_factory=lambda: os.getenv("REDDIT_DRY_RUN", "false").lower() in ("true", "1", "yes")
    )
    auto_start: bool = Field(
        default_factory=lambda: os.getenv("REDDIT_AUTO_START", "false").lower() in ("true", "1", "yes")
    )

    # Browser Execution
    headless: bool = Field(
        default_factory=lambda: os.getenv("REDDIT_HEADLESS", "false").lower() in ("true", "1", "yes")
    )
    browser_data_dir: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_BROWSER_DATA_DIR",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_data")
        )
    )

    # Standalone Daily Post Scheduling (Legacy / Optional, disabled by default in comments mode)
    daily_post_limit: int = Field(
        default_factory=lambda: int(os.getenv("REDDIT_DAILY_POST_LIMIT", "0"))
    )
    post_delay_min: int = Field(default_factory=lambda: int(os.getenv("REDDIT_DELAY_MIN", "1800")))
    post_delay_max: int = Field(default_factory=lambda: int(os.getenv("REDDIT_DELAY_MAX", "2700")))
    title_prefix: str = Field(
        default_factory=lambda: os.getenv("REDDIT_TITLE_PREFIX", "[Interview Prep Guide]")
    )
    title_templates: List[str] = Field(
        default_factory=lambda: [
            "{prefix} Technical & Behavioral Interview Breakdown: Core Frameworks ({date})",
            "Software Engineering Interview Cheat Sheet: Patterns, Traps & STAR Framework • {date}",
            "Ace Your Next System Design & Behavioral Round: Practical Guidelines ({date})",
            "Job Search & Interview Prep Blueprint: High-Impact Questions to Ask the Hiring Team ({date})",
            "{prefix} Key Behavioral & Technical Takeaways for Candidates ({date})"
        ]
    )
    first_comment_enabled: bool = Field(
        default_factory=lambda: False if os.getenv("REDDIT_WARMUP_MODE", "true").lower() in ("true", "1", "yes") else (os.getenv("REDDIT_FIRST_COMMENT_ENABLED", "false").lower() in ("true", "1", "yes"))
    )
    cta_style: str = Field(
        default_factory=lambda: os.getenv("REDDIT_CTA_STYLE", "clean").lower()
    )
    first_comment_cta_clean: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_FIRST_COMMENT_CLEAN",
            "**Key Interview Takeaways for Job Seekers:**\n\n"
            "• **Clarify Constraints First:** Never jump straight into coding or architecture without asking about data bounds, concurrency, and throughput.\n"
            "• **Master the STAR Method:** Frame your behavioral answers with Situation, Task, Action, and quantifiable Results.\n"
            "• **Reverse Interviewing:** Always ask the hiring manager about team bottlenecks and 90-day success criteria."
        )
    )
    first_comment_cta_direct: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_FIRST_COMMENT_DIRECT",
            "**Key Interview Takeaways for Job Seekers:**\n\n"
            "• **Clarify Constraints First:** Always talk through edge cases and constraints out loud before writing code.\n"
            "• **Structure Behavioral Answers:** Use STAR method (Situation, Task, Action, Result) with real impact metrics.\n\n"
            "🎯 *Want real-time AI guidance during your mock interview prep?* "
            "[Check out MyInterview Copilot](https://myinterviewcopilot.com)"
        )
    )
    media_image_path: str = Field(
        default_factory=lambda: os.getenv(
            "REDDIT_MEDIA_PATH",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
        )
    )

    @property
    def first_comment_cta(self) -> str:
        return self.first_comment_cta_direct if self.cta_style == "direct" else self.first_comment_cta_clean

    @property
    def target_subreddits(self) -> List[str]:
        return [s.strip().replace("r/", "") for s in self.target_subreddits_raw.split(",") if s.strip()]

    @property
    def target_keywords(self) -> List[str]:
        return [k.strip() for k in self.target_keywords_raw.split(",") if k.strip()]

    @property
    def negative_keywords(self) -> List[str]:
        return [k.strip().lower() for k in self.negative_keywords_raw.split(",") if k.strip()]

    @property
    def rest_blocks(self) -> List[str]:
        return [b.strip() for b in self.rest_blocks_raw.split(",") if b.strip()]


config = RedditConfig()
