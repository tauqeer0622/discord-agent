import os
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables across x_engine, discord_agent, and repository root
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

class AppConfig(BaseModel):
    # Company Profile
    company_name: str = Field(default_factory=lambda: os.getenv("COMPANY_NAME", "ApexTrading"))
    company_one_liner: str = Field(default_factory=lambda: os.getenv("COMPANY_ONE_LINER", "Next-gen AI trading terminal for crypto & equities."))
    company_cta: str = Field(default_factory=lambda: os.getenv("COMPANY_CTA", "Check out our live market insights or DM us for early access!"))
    company_url: str = Field(default_factory=lambda: os.getenv("COMPANY_URL", "https://apextrading.ai"))

    # Keywords & Targeting (Covering Global Financial Centers: US, Europe, Global FX & Crypto)
    target_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "TARGET_KEYWORDS",
            "SPY trading, QQQ technical analysis, Nasdaq chart analysis, bitcoin trading, crypto technical analysis, ethereum trading, EURUSD forex, GBPUSD trading, XAUUSD gold trading, S&P 500 futures, forex London session, forex New York session, DXY dollar index, US stock market analysis, options flow trading, solana trading, crypto market structure, DAX index trading, crude oil trading, price action trading"
        )
    )
    negative_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "NEGATIVE_KEYWORDS",
            "airdrop, giveaway, free coins, dm me for signals, whatsapp group, presale, claim free, 100x gem, downloader, firestick, iptv, sky glass, codes, apk, nifty, nifty50, banknifty, sensex, sebi, bse, zerodha, groww, angelone, dhan, finnifty"
        )
    )

    # Thread Sweet-Spot & Medium Account Targeting (Anti-Spam Filter Guardrails)
    search_tab: str = Field(default_factory=lambda: os.getenv("SEARCH_TAB", "live").lower())  # "live" (Latest) to target fresh peer discussions, "top" for viral
    max_thread_replies: int = Field(default_factory=lambda: int(os.getenv("MAX_THREAD_REPLIES", "6")))  # Threads <= 6 replies guarantee no spam fold & prime card visibility
    min_thread_likes: int = Field(default_factory=lambda: int(os.getenv("MIN_THREAD_LIKES", "2")))  # Skip 0-like ghost/bot posts
    max_thread_likes: int = Field(default_factory=lambda: int(os.getenv("MAX_THREAD_LIKES", "250")))  # Skip mega-viral posts (>250 likes) to avoid quality filter suppression
    max_author_followers: int = Field(default_factory=lambda: int(os.getenv("MAX_AUTHOR_FOLLOWERS", "10000")))  # Skip accounts with >10k followers to guarantee #1 top comment visibility
    skip_verified_accounts: bool = Field(default_factory=lambda: os.getenv("SKIP_VERIFIED_ACCOUNTS", "true").lower() in ("true", "1", "yes"))  # Skip verified checkmark accounts to avoid algorithmic reply suppression
    filter_out_replies: bool = Field(default_factory=lambda: os.getenv("FILTER_OUT_REPLIES", "true").lower() in ("true", "1", "yes"))  # Injects -filter:replies into search
    skip_verified_orgs: bool = Field(default_factory=lambda: os.getenv("SKIP_VERIFIED_ORGS", "true").lower() in ("true", "1", "yes"))  # Skip corporate/gov accounts

    # Media & Image Attachment (5:1 Image-to-Text Cadence)
    attach_image: bool = Field(default_factory=lambda: os.getenv("ATTACH_IMAGE", "true").lower() in ("true", "1", "yes"))
    image_ratio_cadence: int = Field(default_factory=lambda: int(os.getenv("IMAGE_RATIO_CADENCE", "5")))  # 5 image comments, then 1 text comment
    media_image_path: str = Field(default_factory=lambda: os.getenv("MEDIA_IMAGE_PATH", "./media"))
    image_rotation_hours: float = Field(default_factory=lambda: float(os.getenv("IMAGE_ROTATION_HOURS", "2.0")))

    # AWS S3 Integration (Fetch JSON & dynamically create Market News card)
    s3_enabled: bool = Field(default_factory=lambda: os.getenv("S3_ENABLED", "true").lower() in ("true", "1", "yes"))
    aws_access_key_id: Optional[str] = Field(default_factory=lambda: os.getenv("AWS_ACCESS_KEY_ID", ""))
    aws_secret_access_key: Optional[str] = Field(default_factory=lambda: os.getenv("AWS_SECRET_ACCESS_KEY", ""))
    aws_region: str = Field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))
    s3_bucket_name: str = Field(default_factory=lambda: os.getenv("S3_BUCKET_NAME", ""))
    s3_json_key: str = Field(default_factory=lambda: os.getenv("S3_JSON_KEY", "latest_news.json"))
    s3_public_url: str = Field(default_factory=lambda: os.getenv("S3_PUBLIC_URL", ""))

    # AI Configuration
    openai_api_key: Optional[str] = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_model: str = Field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))

    # Anti-Ban / Human Pacing & Rate Limits
    dry_run: bool = Field(default_factory=lambda: os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes"))
    auto_start: bool = Field(default_factory=lambda: os.getenv("AUTO_START", "false").lower() in ("true", "1", "yes"))
    min_delay_seconds: int = Field(default_factory=lambda: int(os.getenv("MIN_DELAY_SECONDS", "240")))
    max_delay_seconds: int = Field(default_factory=lambda: int(os.getenv("MAX_DELAY_SECONDS", "480")))
    daily_comment_limit: int = Field(default_factory=lambda: int(os.getenv("DAILY_COMMENT_LIMIT", "12")))
    session_comments_limit: int = Field(default_factory=lambda: int(os.getenv("SESSION_COMMENTS_LIMIT", "3")))
    session_cooldown_seconds: int = Field(default_factory=lambda: int(os.getenv("SESSION_COOLDOWN_SECONDS", "1200")))

    # Browser
    headless: bool = Field(default_factory=lambda: True if os.name != "nt" else (os.getenv("HEADLESS", "false").lower() in ("true", "1", "yes")))
    browser_data_dir: str = Field(default_factory=lambda: os.getenv("BROWSER_DATA_DIR", "./browser_data"))

    # Direct Auth Token (optional - bypass manual login)
    x_auth_token: Optional[str] = Field(default_factory=lambda: os.getenv("X_AUTH_TOKEN", ""))

    # Server
    web_host: str = Field(default_factory=lambda: os.getenv("WEB_HOST", "127.0.0.1"))
    web_port: int = Field(default_factory=lambda: int(os.getenv("WEB_PORT", "8000")))

    @property
    def target_keywords(self) -> List[str]:
        return [k.strip() for k in self.target_keywords_raw.split(",") if k.strip()]

    @property
    def negative_keywords(self) -> List[str]:
        return [k.strip().lower() for k in self.negative_keywords_raw.split(",") if k.strip()]


    def update_from_dict(self, data: dict):
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)

config = AppConfig()
