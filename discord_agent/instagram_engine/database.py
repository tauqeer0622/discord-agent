import os
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instagram_data.db")


def _get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes SQLite schema for Instagram comments, scanned posts, and audit logs."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.execute("PRAGMA busy_timeout = 5000")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS instagram_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT,
                post_url TEXT,
                post_author TEXT,
                post_caption TEXT,
                comment_text TEXT,
                hashtag TEXT,
                mode TEXT DEFAULT 'live',
                status TEXT DEFAULT 'success',
                error_message TEXT,
                commented_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS instagram_scanned_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT UNIQUE,
                post_url TEXT,
                author TEXT,
                caption TEXT,
                hashtag TEXT,
                status TEXT DEFAULT 'scanned',
                scanned_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS instagram_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                level TEXT,
                message TEXT
            )
        """)

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ig_comments_date ON instagram_comments(commented_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ig_comments_author ON instagram_comments(post_author)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ig_comments_url ON instagram_comments(post_url)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ig_scanned_post_id ON instagram_scanned_posts(post_id)")
        conn.commit()


# Initialize database upon module load
init_db()


def add_log(level: str, message: str):
    """Appends an operational log entry."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO instagram_logs (timestamp, level, message) VALUES (?, ?, ?)",
            (now, level.upper(), message)
        )
        conn.commit()


def record_comment(
    post_id: str,
    post_url: Optional[str],
    post_author: str,
    post_caption: str,
    comment_text: str,
    hashtag: str,
    mode: str,
    status: str,
    error_message: Optional[str] = None
) -> int:
    """Records an autonomous comment placed under an Instagram Reel or post."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO instagram_comments (
                post_id, post_url, post_author, post_caption, comment_text,
                hashtag, mode, status, error_message, commented_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            post_id, post_url, post_author, post_caption, comment_text,
            hashtag, mode, status, error_message, now
        ))
        conn.commit()
        return cursor.lastrowid


def save_scanned_post(
    post_id: str,
    post_url: str,
    author: str,
    caption: str,
    hashtag: str,
    status: str = "scanned"
):
    """Persists a discovered Instagram post so it is not processed repeatedly."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO instagram_scanned_posts (
                post_id, post_url, author, caption, hashtag, status, scanned_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (post_id, post_url, author, caption, hashtag, status, now))
        conn.commit()


def is_post_commented(post_id: str, post_url: Optional[str] = None) -> bool:
    """Checks if we have already posted a comment to this post ID or canonical URL in live mode."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM instagram_comments WHERE post_id = ? AND status = 'success' AND mode = 'live' LIMIT 1",
            (post_id,)
        )
        if cursor.fetchone():
            return True

        if post_url:
            canonical_url = post_url.split("?")[0].rstrip("/")
            cursor.execute(
                "SELECT id FROM instagram_comments WHERE post_url LIKE ? AND status = 'success' AND mode = 'live' LIMIT 1",
                (f"{canonical_url}%",)
            )
            if cursor.fetchone():
                return True

    return False


def is_author_recently_commented(author: str, days: Optional[int] = None, hours: Optional[int] = None) -> bool:
    """Enforces creator cooldown (never comment on the same creator twice within N days or hours)."""
    if not author:
        return False
    if hours is not None:
        delta = timedelta(hours=hours)
    else:
        delta = timedelta(days=days if days is not None else 7)
    cutoff = (datetime.now(timezone.utc) - delta).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM instagram_comments WHERE LOWER(post_author) = LOWER(?) AND commented_at > ? AND status = 'success' AND mode = 'live' LIMIT 1",
            (author.strip().lstrip("@"), cutoff)
        )
        return cursor.fetchone() is not None


def get_comments_today_count() -> int:
    """Returns number of successful comments placed today (UTC)."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM instagram_comments WHERE status = 'success' AND commented_at LIKE ?",
            (f"{today_prefix}%",)
        )
        return cursor.fetchone()[0]


def get_recent_comment_texts(limit: int = 40) -> List[str]:
    """Retrieves recent comment texts for anti-repetition Jaccard checks."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT comment_text FROM instagram_comments WHERE status = 'success' ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        rows = cursor.fetchall()
        return [r["comment_text"] for r in rows if r["comment_text"]]


def get_recent_comments(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns list of recent Instagram comments for the dashboard table."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM instagram_comments ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return [dict(r) for r in cursor.fetchall()]


def get_scanned_posts(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns list of scanned Instagram posts for dashboard preview."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM instagram_scanned_posts ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return [dict(r) for r in cursor.fetchall()]


def get_recent_logs(limit: int = 80) -> List[Dict[str, Any]]:
    """Returns recent log entries for the dashboard console."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM instagram_logs ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return [dict(r) for r in cursor.fetchall()]


def get_stats() -> Dict[str, Any]:
    """Aggregates summary metrics for dashboard telemetry cards."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM instagram_comments WHERE status = 'success'")
        total_comments = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT post_author) FROM instagram_comments WHERE status = 'success'")
        unique_creators = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM instagram_scanned_posts")
        total_scanned = cursor.fetchone()[0]

    return {
        "comments_today": get_comments_today_count(),
        "total_comments": total_comments,
        "unique_creators": unique_creators,
        "total_scanned": total_scanned
    }
