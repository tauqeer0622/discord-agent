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
_root_env = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
if os.path.exists(_root_env):
    load_dotenv(_root_env)


class InstagramConfig(BaseModel):
    # Instagram Credentials (Optional - session cookies preserved in browser_data)
    instagram_username: Optional[str] = Field(default_factory=lambda: os.getenv("INSTAGRAM_USERNAME", ""))
    instagram_password: Optional[str] = Field(default_factory=lambda: os.getenv("INSTAGRAM_PASSWORD", ""))

    # Target Hashtags & Financial Trading Niches
    target_hashtags_raw: str = Field(
        default_factory=lambda: os.getenv(
            "INSTAGRAM_TARGET_HASHTAGS",
            "trading, stockmarket, technicalanalysis, cryptotrading, forex, priceaction, daytrading, swingtrading, optionstrading, bitcointrading, chartpatterns, spy, qqq, wallstreet"
        )
    )

    # Curated Seed Trading Creators / Market Streamers
    target_creators_raw: str = Field(
        default_factory=lambda: os.getenv(
            "INSTAGRAM_TARGET_CREATORS",
            "trader.dna, rayner.teo, forex_trading, crypto.insiders, tradingview, investingcom, stockmarket_daily, marketwatch, thetradingchannel, financialjuice"
        )
    )

    # Target Keywords for Discovering High-Intent Trading Discussions
    target_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "INSTAGRAM_TARGET_KEYWORDS",
            "SPY trading, QQQ technical analysis, Nasdaq chart analysis, bitcoin trading, crypto technical analysis, ethereum trading, EURUSD forex, GBPUSD trading, XAUUSD gold trading, S&P 500 futures, price action trading, options flow, market structure"
        )
    )

    # Negative Keywords: Spam, fake signals, telegram groups, giveaways
    negative_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "INSTAGRAM_NEGATIVE_KEYWORDS",
            "airdrop, giveaway, free coins, dm me for signals, whatsapp group, presale, claim free, 100x gem, downloader, firestick, iptv, sky glass, codes, apk, nifty, nifty50, banknifty, sensex, sebi, bse, zerodha, groww, angelone, dhan, finnifty, recovery, binary options"
        )
    )

    # Brand Identity: BR Axis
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

    # Ultra-Safe Pacing Limits for Instagram
    daily_comment_limit: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_DAILY_COMMENT_LIMIT", "12"))
    )
    min_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_MIN_DELAY_SECONDS", "300"))  # 5 mins safe spacing
    )
    max_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_MAX_DELAY_SECONDS", "600"))  # 10 mins safe spacing
    )

    # Session Batching (2-3 comments per burst followed by 45-min cooldown)
    session_comments_limit: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_SESSION_COMMENTS_LIMIT", "3"))
    )
    session_cooldown_seconds: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_SESSION_COOLDOWN_SECONDS", "2700"))  # 45 mins
    )

    # Reading Dwell Emulation (20s - 45s before commenting)
    min_read_dwell_seconds: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_MIN_DWELL_SECONDS", "20"))
    )
    max_read_dwell_seconds: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_MAX_DWELL_SECONDS", "45"))
    )

    # Author Cooldown: Never comment on the same creator within 7 days
    author_cooldown_days: int = Field(
        default_factory=lambda: int(os.getenv("INSTAGRAM_AUTHOR_COOLDOWN_DAYS", "7"))
    )

    # 24H Strict Working-Hours Schedule
    rest_schedule_enabled: bool = Field(
        default_factory=lambda: os.getenv("REST_SCHEDULE_ENABLED", "true").lower() in ("true", "1", "yes")
    )
    rest_blocks_raw: str = Field(
        default_factory=lambda: os.getenv("REST_BLOCKS", "01:00-05:00,08:00-12:00")
    )

    # Operating Mode: "comments"
    engine_mode: str = Field(
        default_factory=lambda: os.getenv("INSTAGRAM_ENGINE_MODE", "comments")
    )

    # Safety & Warm-Up Phase
    warmup_mode: bool = Field(
        default_factory=lambda: os.getenv("INSTAGRAM_WARMUP_MODE", "true").lower() in ("true", "1", "yes")
    )
    circuit_breaker_enabled: bool = Field(
        default_factory=lambda: os.getenv("INSTAGRAM_CIRCUIT_BREAKER", "true").lower() in ("true", "1", "yes")
    )

    # Execution flags
    dry_run: bool = Field(
        default_factory=lambda: os.getenv("INSTAGRAM_DRY_RUN", "false").lower() in ("true", "1", "yes")
    )
    auto_start: bool = Field(
        default_factory=lambda: os.getenv("INSTAGRAM_AUTO_START", "false").lower() in ("true", "1", "yes")
    )
    headless: bool = Field(
        default_factory=lambda: os.getenv("INSTAGRAM_HEADLESS", "false").lower() in ("true", "1", "yes")
    )

    # Browser & Profile persistence
    browser_data_dir: str = Field(
        default_factory=lambda: os.path.abspath(
            os.getenv("INSTAGRAM_BROWSER_DATA_DIR", os.path.join(os.path.dirname(__file__), "browser_data"))
        )
    )

    @property
    def target_hashtags(self) -> List[str]:
        return [h.strip().lstrip("#").lower() for h in self.target_hashtags_raw.split(",") if h.strip()]

    @property
    def target_creators(self) -> List[str]:
        return [c.strip().lstrip("@").lower() for c in self.target_creators_raw.split(",") if c.strip()]

    @property
    def target_keywords(self) -> List[str]:
        return [k.strip().lower() for k in self.target_keywords_raw.split(",") if k.strip()]

    @property
    def negative_keywords(self) -> List[str]:
        return [k.strip().lower() for k in self.negative_keywords_raw.split(",") if k.strip()]

    @property
    def rest_blocks(self) -> List[tuple]:
        blocks = []
        for b in self.rest_blocks_raw.split(","):
            b = b.strip()
            if "-" in b:
                s, e = b.split("-", 1)
                blocks.append((s.strip(), e.strip()))
        return blocks

    def is_in_rest_period(self) -> bool:
        if not self.rest_schedule_enabled:
            return False
        import time
        now_str = time.strftime("%H:%M")
        for start_str, end_str in self.rest_blocks:
            if start_str <= end_str:
                if start_str <= now_str <= end_str:
                    return True
            else:
                if now_str >= start_str or now_str <= end_str:
                    return True
        return False


config = InstagramConfig()
