import os
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables across facebook_engine, discord_agent, and repository root
load_dotenv()
_local_env = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_local_env):
    load_dotenv(_local_env)
_parent_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_parent_env):
    load_dotenv(_parent_env)
_root_env = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
if os.path.exists(_root_env):
    load_dotenv(_root_env)


class FacebookConfig(BaseModel):
    # Authentication
    fb_email: Optional[str] = Field(default_factory=lambda: os.getenv("FB_EMAIL", ""))
    fb_password: Optional[str] = Field(default_factory=lambda: os.getenv("FB_PASSWORD", ""))

    # Target Groups or Pages (Comma-separated URLs or IDs)
    target_groups_raw: str = Field(
        default_factory=lambda: os.getenv("FB_TARGET_GROUPS", "feed")
    )

    # Keywords (Covering Global Financial Centers: US, Europe, Global FX & Crypto)
    target_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "FB_TARGET_KEYWORDS",
            "SPY trading, QQQ technical analysis, Nasdaq chart analysis, bitcoin trading, crypto technical analysis, ethereum trading, EURUSD forex, GBPUSD trading, XAUUSD gold trading, S&P 500 futures, forex London session, forex New York session, DXY dollar index, US stock market analysis, options flow trading, solana trading, crypto market structure, DAX index trading, crude oil trading, price action trading"
        )
    )
    negative_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "FB_NEGATIVE_KEYWORDS",
            "giveaway, airdrop, dm me, whatsapp, free signals, pump, downloader, firestick, iptv, sky glass, codes, apk, nifty, nifty50, banknifty, sensex, sebi, bse, zerodha, groww, angelone, dhan, finnifty"
        )
    )

    # Account & Engagement Filtering (Target Medium Accounts)
    skip_verified_accounts: bool = Field(
        default_factory=lambda: os.getenv("FB_SKIP_VERIFIED", "true").lower() in ("true", "1", "yes")
    )
    max_post_likes: int = Field(
        default_factory=lambda: int(os.getenv("FB_MAX_POST_LIKES", "300"))
    )
    max_post_comments: int = Field(
        default_factory=lambda: int(os.getenv("FB_MAX_POST_COMMENTS", "60"))
    )
    min_post_likes: int = Field(
        default_factory=lambda: int(os.getenv("FB_MIN_POST_LIKES", "1"))
    )
    mega_accounts_blacklist_raw: str = Field(
        default_factory=lambda: os.getenv(
            "FB_MEGA_BLACKLIST",
            "bitcoin magazine, bloomberg, cnbc, forbes, robert kiyosaki, binance, cointelegraph, crypto.com, reuters, yahoo finance, investing.com, wsj, marketwatch"
        )
    )

    # Brand & CTA Identity
    company_name: str = Field(default_factory=lambda: os.getenv("COMPANY_NAME", "SpikeSignals"))
    company_one_liner: str = Field(
        default_factory=lambda: os.getenv("COMPANY_ONE_LINER", "Real-time trading analytics, economic calendar catalysts, and macro alerts.")
    )
    company_cta: str = Field(
        default_factory=lambda: os.getenv("FB_CTA_TEXT", "")
    )
    company_url: str = Field(default_factory=lambda: os.getenv("COMPANY_URL", "https://discord.gg/4av5x7Faa3"))

    # Autonomous Commenting Limits & Pacing (Mirroring X Engine)
    daily_comment_limit: int = Field(
        default_factory=lambda: int(os.getenv("FB_DAILY_COMMENT_LIMIT", "10"))
    )
    min_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("FB_MIN_DELAY_SECONDS", "240"))  # 4 mins safe pacing
    )
    max_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("FB_MAX_DELAY_SECONDS", "480"))  # 8 mins safe pacing
    )
    attach_image: bool = Field(
        default_factory=lambda: os.getenv("FB_ATTACH_IMAGE", "true").lower() in ("true", "1", "yes")
    )

    # Standalone Daily Post Scheduling (Disabled: Handled manually by Marketing Team)
    daily_post_limit: int = Field(
        default_factory=lambda: int(os.getenv("FB_DAILY_POST_LIMIT", "0"))
    )
    post_delay_min: int = Field(default_factory=lambda: int(os.getenv("FB_DELAY_MIN", "1800")))
    post_delay_max: int = Field(default_factory=lambda: int(os.getenv("FB_DELAY_MAX", "3600")))

    # Operating Mode: "comments" (Automated discussion commenting only)
    engine_mode: str = Field(
        default_factory=lambda: os.getenv("FB_ENGINE_MODE", "comments")
    )

    # Safety & Warm-Up Phase
    warmup_mode: bool = Field(
        default_factory=lambda: os.getenv("FB_WARMUP_MODE", "true").lower() in ("true", "1", "yes")
    )
    circuit_breaker_enabled: bool = Field(
        default_factory=lambda: os.getenv("FB_CIRCUIT_BREAKER", "true").lower() in ("true", "1", "yes")
    )
    headless: bool = Field(
        default_factory=lambda: os.getenv("FB_HEADLESS", "false").lower() in ("true", "1", "yes")
    )

    # Caption Templates for standalone posts
    caption_prefix: str = Field(
        default_factory=lambda: os.getenv("FB_CAPTION_PREFIX", "📊 SpikeSignals Daily Macro Brief")
    )
    caption_templates: List[str] = Field(
        default_factory=lambda: [
            "{prefix} — Key Economic Catalysts & Market Structure • {date}\n\n"
            "Here is today's morning macro breakdown and high-impact volatility thresholds mapped out.\n\n"
            "Key Observations:\n"
            "• Major liquidity pools and absorption levels highlighted on the attached card.\n"
            "• Watching upcoming central bank & labor prints for macro direction.\n\n"
            "#trading #crypto #stocks #macroeconomics #marketanalysis",

            "Daily Financial Overview & Volatility Map — {date}\n\n"
            "Macro catalysts, central bank speakers, and key support/resistance zones for today's sessions.\n\n"
            "• Attached infographic maps out volume flow & macro expectations.\n"
            "• Trade disciplined and manage risk around high-impact releases.\n\n"
            "#DayTrading #Bitcoin #StockMarket #SpikeSignals",

            "{prefix}: Economic Calendar & Order Flow Structure ({date})\n\n"
            "Morning recap of major global financial drivers and market absorption levels.\n\n"
            "Review the attached card for mapped catalysts across US, European, and Asian market sessions.\n\n"
            "#finance #economiccalendar #investing #forex"
        ]
    )

    # OpenAI API Key
    openai_api_key: Optional[str] = Field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", "")
    )

    # Flags
    dry_run: bool = Field(
        default_factory=lambda: os.getenv("FB_DRY_RUN", "false").lower() in ("true", "1", "yes")
    )
    auto_start: bool = Field(
        default_factory=lambda: os.getenv("FB_AUTO_START", "false").lower() in ("true", "1", "yes")
    )

    # Browser Execution (Headless strictly forbidden on Windows/RDP)
    headless: bool = Field(
        default_factory=lambda: False if os.name == "nt" else (os.getenv("FB_HEADLESS", "false").lower() in ("true", "1", "yes"))
    )
    browser_data_dir: str = Field(
        default_factory=lambda: os.getenv(
            "FB_BROWSER_DATA_DIR",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_data")
        )
    )

    # Media Source Directory
    media_image_path: str = Field(
        default_factory=lambda: os.getenv("FB_MEDIA_PATH", "../x_engine/media")
    )

    @property
    def target_groups(self) -> List[str]:
        items = [s.strip() for s in self.target_groups_raw.split(",") if s.strip()]
        return items or ["feed"]

    @property
    def target_keywords(self) -> List[str]:
        items = [s.strip().lower() for s in self.target_keywords_raw.split(",") if s.strip()]
        return items or ["crypto trading", "bitcoin trading", "forex trading", "stock market trading"]

    @property
    def negative_keywords(self) -> List[str]:
        items = [s.strip().lower() for s in self.negative_keywords_raw.split(",") if s.strip()]
        return items

    @property
    def mega_accounts_blacklist(self) -> List[str]:
        items = [s.strip().lower() for s in self.mega_accounts_blacklist_raw.split(",") if s.strip()]
        return items


config = FacebookConfig()
