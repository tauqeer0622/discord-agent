"""
config.py - YouTube Live Chat & Growth Engine Configuration

Manages settings, target channels, live monitoring intervals, anti-spam delays,
and AI generation parameters. Loaded from .env with fallback defaults.
"""

import os
import sys
from typing import List, Optional
from pydantic import BaseModel, Field


def _get_default_target_channels() -> str:
    """Returns configured channels or loads the full 229 trading creators catalog."""
    env_channels = os.getenv("YT_TARGET_CHANNELS")
    if env_channels and env_channels.strip():
        return env_channels.strip()

    try:
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if root_dir not in sys.path:
            sys.path.insert(0, root_dir)
        import build_directory
        handles = [c["handle"].strip() for c in build_directory.CREATORS if c.get("handle")]
        if handles:
            return ",".join(handles)
    except Exception:
        pass

    return "@TopstepOfficial,@TradesbyMatt,@PatrickWieland,@CarmineRosato,@CryptoBanterGroup,@TheTradingChannel,@RaynerTeo,@CoinBureau"


class YouTubeConfig(BaseModel):
    # Channel Monitoring (Defaults to full 229 verified trading creator catalog)
    target_channels_raw: str = Field(
        default_factory=_get_default_target_channels
    )

    # Polling & Discovery
    check_interval_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_CHECK_INTERVAL_SECONDS", "30"))
    )

    # Multi-Stream Concurrent Capacity & Pacing (Up to 10 Simultaneous Desks)
    max_concurrent_streams: int = Field(
        default_factory=lambda: int(os.getenv("YT_MAX_CONCURRENT_STREAMS", "10"))
    )
    cycle_interval_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_CYCLE_INTERVAL_SECONDS", "60"))
    )

    # Pacing & Interaction Delays: 6s stagger floor across 10 streams = 60s per room
    min_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_MIN_DELAY_SECONDS", "6"))
    )
    max_delay_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_MAX_DELAY_SECONDS", "65"))
    )

    # Continuous Broadcasting Mode (0 = Unlimited; runs continuously until streamer goes offline)
    max_messages_per_stream: int = Field(
        default_factory=lambda: int(os.getenv("YT_MAX_MESSAGES_PER_STREAM", "0"))
    )
    daily_message_limit: int = Field(
        default_factory=lambda: int(os.getenv("YT_DAILY_MESSAGE_LIMIT", "0"))
    )

    # Global Live Discovery & Targeting Modes
    # Options: "global" (worldwide live search), "hybrid" (global + 229 verified channels), "channels" (channels only)
    discovery_mode: str = Field(
        default_factory=lambda: os.getenv("YT_DISCOVERY_MODE", "global")
    )
    global_keywords_raw: str = Field(
        default_factory=lambda: os.getenv(
            "YT_GLOBAL_KEYWORDS",
            "bitcoin live trading, crypto live stream, day trading live, forex live, crypto trading live, futures trading live, scalping live, solana live trading, live trading nq, crypto market live, stock market live"
        )
    )

    # Operational Modes
    engine_mode: str = Field(
        default_factory=lambda: os.getenv("YT_ENGINE_MODE", "live_chat")  # live_chat | comments | hybrid
    )
    warmup_mode: bool = Field(
        default_factory=lambda: os.getenv("YT_WARMUP_MODE", "false").lower() in ("true", "1", "yes")
    )
    headless: bool = Field(
        default_factory=lambda: os.getenv("YT_HEADLESS", "false").lower() in ("true", "1", "yes")
    )
    dry_run: bool = Field(
        default_factory=lambda: os.getenv("YT_DRY_RUN", "false").lower() in ("true", "1", "yes")
    )

    # ── Account Safety & Circuit Breaker Settings ─────────────────────────────

    # Circuit Breaker: auto-ejects a channel after N consecutive posting failures
    circuit_breaker_enabled: bool = Field(
        default_factory=lambda: os.getenv("YT_CIRCUIT_BREAKER", "true").lower() in ("true", "1", "yes")
    )
    circuit_breaker_max_fails: int = Field(
        default_factory=lambda: int(os.getenv("YT_CIRCUIT_BREAKER_MAX_FAILS", "3"))
    )
    # Blacklist duration (seconds) for a channel that tripped the circuit breaker (default 1 hour)
    circuit_breaker_cooldown_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_CIRCUIT_BREAKER_COOLDOWN_SECONDS", "3600"))
    )

    # Micro-Breather: after this many consecutive messages across ALL tabs, pause briefly
    breather_every_n_messages: int = Field(
        default_factory=lambda: int(os.getenv("YT_BREATHER_EVERY_N_MESSAGES", "25"))
    )
    breather_min_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_BREATHER_MIN_SECONDS", "90"))
    )
    breather_max_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_BREATHER_MAX_SECONDS", "180"))
    )

    # Velocity Guard: pause ALL posting for this long when YouTube detects "too fast" (seconds)
    velocity_guard_pause_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_VELOCITY_GUARD_PAUSE_SECONDS", "1800"))
    )

    # Exponential back-off on per-message failure: base wait in seconds (doubles each retry, max 3 retries)
    retry_base_seconds: int = Field(
        default_factory=lambda: int(os.getenv("YT_RETRY_BASE_SECONDS", "10"))
    )

    # Brand Identity (SpikeSignals App)
    company_name: str = Field(
        default_factory=lambda: os.getenv("YT_COMPANY_NAME", "SpikeSignals")
    )
    company_one_liner: str = Field(
        default_factory=lambda: os.getenv(
            "YT_COMPANY_ONE_LINER",
            "Institutional real-time anomaly radar & whale volume flow detector."
        )
    )
    company_url: str = Field(
        default_factory=lambda: os.getenv("YT_COMPANY_URL", "https://spikesignals.com")
    )

    # AI Configuration
    openai_api_key: Optional[str] = Field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY")
    )
    openai_model: str = Field(
        default_factory=lambda: os.getenv("YT_OPENAI_MODEL", "gpt-4o-mini")
    )

    # Persistence Paths
    browser_data_dir: str = Field(
        default_factory=lambda: os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "yt_browser_profile"
        )
    )
    db_path: str = Field(
        default_factory=lambda: os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "youtube_data.db"
        )
    )

    @property
    def target_channels(self) -> List[str]:
        """Returns clean list of target channel handles or URLs."""
        if not self.target_channels_raw:
            return []
        channels = []
        for ch in self.target_channels_raw.split(","):
            c = ch.strip()
            if not c:
                continue
            # Normalize handle: ensure it starts with @ or full URL
            if not c.startswith("@") and not c.startswith("http") and not c.startswith("UC"):
                c = f"@{c}"
            channels.append(c)
        return channels

    @property
    def global_keywords(self) -> List[str]:
        """Returns list of global YouTube search queries for active live trading streams."""
        if not self.global_keywords_raw:
            return ["crypto live", "bitcoin trading live", "day trading live", "forex live"]
        return [k.strip() for k in self.global_keywords_raw.split(",") if k.strip()]

    def update_channels(self, channels: List[str]):
        """Helper to update channel list."""
        self.target_channels_raw = ",".join(channels)


config = YouTubeConfig()
