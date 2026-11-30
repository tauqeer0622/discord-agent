import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
if (BASE_DIR.parent / ".env").exists():
    load_dotenv(BASE_DIR.parent / ".env")

# Telegram MTProto API Credentials
TELEGRAM_API_ID = os.getenv("TELEGRAM_API_ID", "").strip()
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH", "").strip()
TELEGRAM_PHONE = os.getenv("TELEGRAM_PHONE", "").strip()

# Session path (stores SQLite auth keys locally in telegram_engine)
_engine_dir = Path(__file__).resolve().parent
OUTREACH_SESSION_FILE = str(_engine_dir / "tg_outreach_session")

# Database path for outreach audit trail
DB_PATH = str(_engine_dir / "telegram_outreach.db")

# Path to scraped Telegram audience database (33k+ leads)
AUDIENCE_DB_PATH = str(BASE_DIR / "telegram_local_storage.db")

# Safeguarded 2-Step DM Outreach Settings
TELEGRAM_DAILY_DM_LIMIT = int(os.getenv("TELEGRAM_DAILY_DM_LIMIT", "15"))
TELEGRAM_DM_MIN_DELAY = int(os.getenv("TELEGRAM_DM_MIN_DELAY", "240"))  # 4 mins
TELEGRAM_DM_MAX_DELAY = int(os.getenv("TELEGRAM_DM_MAX_DELAY", "480"))  # 8 mins
TELEGRAM_OUTREACH_DRY_RUN = os.getenv("TELEGRAM_OUTREACH_DRY_RUN", "true").lower() in ("true", "1", "yes")
_raw_invite = os.getenv("TELEGRAM_INVITE_LINK", os.getenv("DISCORD_INVITE_URL", "")).strip()
if not _raw_invite or "x.com" in _raw_invite or "twitter.com" in _raw_invite:
    _raw_invite = "https://spikesignals.com"
TELEGRAM_INVITE_LINK = _raw_invite
TELEGRAM_AUTO_SEND_STEP2 = os.getenv("TELEGRAM_AUTO_SEND_STEP2", "true").lower() in ("true", "1", "yes")

# Intent keywords for financial trading context
INTENT_KEYWORDS = {
    "crypto_trading": ["crypto", "bitcoin", "btc", "eth", "solana", "altcoin", "trading", "futures", "binance", "bybit"],
    "forex_trading": ["forex", "xauusd", "gold", "eurusd", "gbpusd", "usdjpy", "dxy", "fx", "currency"],
    "stock_options": ["stocks", "options", "spy", "qqq", "sp500", "nasdaq", "derivatives", "call", "put"],
    "technical_analysis": ["charts", "charting", "price action", "support", "resistance", "breakout", "indicators", "volume"],
}
