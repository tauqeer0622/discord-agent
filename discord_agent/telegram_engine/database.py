import os
import sqlite3
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from .config import DB_PATH, AUDIENCE_DB_PATH, TELEGRAM_DAILY_DM_LIMIT


def _get_connection(path: Optional[str] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(path or DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def init_db():
    """Initializes tables for Telegram 2-Step DM outreach history and operational logs."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tg_outreach (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE,
                username TEXT,
                first_name TEXT,
                source_channel TEXT,
                intent_tags TEXT,
                message_1 TEXT,
                message_2 TEXT,
                status TEXT NOT NULL,
                mode TEXT DEFAULT 'live',
                error_message TEXT,
                sent_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tg_outreach_status ON tg_outreach(status);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tg_outreach_sent_at ON tg_outreach(sent_at);")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tg_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)
        conn.commit()


# Initialize tables on import
init_db()


def log_message(level: str, message: str):
    """Appends an operational log entry."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        with _get_connection() as conn:
            conn.cursor().execute(
                "INSERT INTO tg_logs (timestamp, level, message) VALUES (?, ?, ?)",
                (now, level.upper(), message)
            )
            conn.commit()
    except Exception:
        pass


def get_outreach_eligible_users(limit: int = 10) -> List[Dict[str, Any]]:
    """
    Fetches active candidate users from the scraped Telegram audience (33k+ leads)
    who have a valid @username and have NOT yet received an outreach DM.
    """
    if not os.path.exists(AUDIENCE_DB_PATH):
        return []

    try:
        # 1. Get list of user_ids already contacted in live tg_outreach
        contacted_ids = set()
        with _get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id FROM tg_outreach WHERE mode = 'live'")
            for r in cursor.fetchall():
                contacted_ids.add(str(r["user_id"]))

        # 2. Query telegram_local_storage.db for eligible leads across the entire scraped audience
        eligible = []
        with _get_connection(AUDIENCE_DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT user_id, username, first_name, last_name, source_channel
                FROM telegram_users
                WHERE username IS NOT NULL AND username != ''
                  AND LOWER(username) NOT LIKE '%bot'
                ORDER BY user_id ASC
            """)

            while True:
                rows = cursor.fetchmany(500)
                if not rows:
                    break
                for r in rows:
                    uid = str(r["user_id"])
                    if uid not in contacted_ids:
                        eligible.append({
                            "user_id": uid,
                            "username": r["username"].lstrip("@"),
                            "first_name": r["first_name"] or "",
                            "last_name": r["last_name"] or "",
                            "source_channel": r["source_channel"] or "",
                            "intent_tags": "crypto_trader"
                        })
                        if len(eligible) >= limit:
                            break
                if len(eligible) >= limit:
                    break
        return eligible
    except Exception as e:
        log_message("ERROR", f"Error fetching outreach eligible users: {e}")
        return []


def record_tg_outreach(
    user_id: str,
    username: str,
    first_name: str,
    source_channel: str,
    intent_tags: str,
    message_1: str,
    status: str,
    mode: str = "live",
    error_message: Optional[str] = None
) -> int:
    """Records the Step 1 DM outreach attempt in the database."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO tg_outreach (
                user_id, username, first_name, source_channel, intent_tags,
                message_1, status, mode, error_message, sent_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(user_id), username, first_name, source_channel, intent_tags,
            message_1, status, mode, error_message, now, now
        ))
        conn.commit()
        return cursor.lastrowid


def update_tg_outreach_step2(user_id: str, message_2: str, status: str = "sent_step2") -> bool:
    """Updates an outreach record when the user replies and Step 2 invite is delivered."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tg_outreach
            SET message_2 = ?, status = ?, updated_at = ?
            WHERE user_id = ?
        """, (message_2, status, now, str(user_id)))
        conn.commit()
        return cursor.rowcount > 0


def get_awaiting_reply_users(limit: int = 20) -> List[Dict[str, Any]]:
    """Fetches users who were sent Step 1 and have not yet received Step 2."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT user_id, username, first_name, source_channel, intent_tags, sent_at
            FROM tg_outreach
            WHERE status = 'sent_step1' AND mode = 'live'
            ORDER BY sent_at DESC
            LIMIT ?
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


def get_tg_outreach_count_today() -> int:
    """Returns total successful Step 1 DMs sent in the current UTC calendar day."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM tg_outreach
            WHERE status IN ('sent_step1', 'sent_step2') AND mode = 'live' AND sent_at LIKE ?
        """, (f"{today_prefix}%",))
        return cursor.fetchone()[0]


def get_tg_outreach_stats() -> Dict[str, Any]:
    """Returns aggregated stats for the dashboard summary."""
    today_count = get_tg_outreach_count_today()
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM tg_outreach WHERE status IN ('sent_step1', 'sent_step2') AND mode = 'live'")
        total_sent = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM tg_outreach WHERE status = 'sent_step2'")
        replied_step2 = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM tg_outreach WHERE status = 'dry_run'")
        dry_runs = cursor.fetchone()[0]

    return {
        "sent_today": today_count,
        "daily_limit": TELEGRAM_DAILY_DM_LIMIT,
        "total_sent": total_sent,
        "replied_step2": replied_step2,
        "dry_runs": dry_runs,
        "conversion_rate": f"{(replied_step2 / total_sent * 100):.1f}%" if total_sent > 0 else "0.0%"
    }


def get_recent_tg_outreach(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns recent outreach audit log items."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, user_id, username, first_name, source_channel, message_1, message_2, status, mode, sent_at, updated_at
            FROM tg_outreach
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


def get_recent_logs(limit: int = 100) -> List[Dict[str, Any]]:
    """Returns recent operational logs."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, timestamp, level, message FROM tg_logs ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in cursor.fetchall()]
