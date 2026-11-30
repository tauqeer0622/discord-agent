import os
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "facebook_data.db")


def _get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes tables for Facebook post history, comment engagement, and operational logs."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.execute("PRAGMA busy_timeout = 5000")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fb_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_group TEXT NOT NULL,
                caption TEXT NOT NULL,
                image_path TEXT,
                post_url TEXT,
                mode TEXT DEFAULT 'live',
                status TEXT NOT NULL,
                error_message TEXT,
                posted_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fb_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT,
                post_url TEXT,
                post_author TEXT,
                post_text TEXT,
                comment_text TEXT NOT NULL,
                target_group TEXT,
                matched_keyword TEXT,
                image_path TEXT,
                mode TEXT DEFAULT 'live',
                status TEXT NOT NULL,
                error_message TEXT,
                commented_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fb_scanned_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT UNIQUE,
                author TEXT,
                content TEXT,
                matched_keyword TEXT,
                url TEXT,
                target_group TEXT,
                status TEXT DEFAULT 'scanned',
                scanned_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fb_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)
        conn.commit()


# Initialize on import
init_db()


def add_log(level: str, message: str):
    """Appends an operational log entry."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _get_connection() as conn:
        conn.cursor().execute(
            "INSERT INTO fb_logs (timestamp, level, message) VALUES (?, ?, ?)",
            (now, level.upper(), message)
        )
        conn.commit()


# ── Standalone Post Operations ──────────────────────────────────────────────

def record_post(
    target_group: str,
    caption: str,
    image_path: Optional[str],
    post_url: Optional[str],
    mode: str,
    status: str,
    error_message: Optional[str] = None
) -> int:
    """Records a submitted Facebook standalone post in the audit trail."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO fb_posts (
                target_group, caption, image_path, post_url, mode, status,
                error_message, posted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            target_group, caption, image_path, post_url, mode, status,
            error_message, now
        ))
        conn.commit()
        return cursor.lastrowid


def get_recent_posts(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns recent submitted posts."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fb_posts ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_posts_today_count() -> int:
    """Returns number of successful/pending live posts made today (UTC)."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM fb_posts WHERE status IN ('success', 'pending_approval') AND mode = 'live' AND posted_at LIKE ?",
            (f"{today_prefix}%",)
        )
        return cursor.fetchone()[0]


def has_image_been_posted(image_path: str, target_group: str) -> bool:
    """Checks if an image has already been posted to the given target group/feed."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM fb_posts WHERE image_path = ? AND target_group = ? AND status IN ('success', 'pending_approval')",
            (image_path, target_group.strip())
        )
        return cursor.fetchone()[0] > 0


# ── Comment & Engagement Operations (Mirroring X Engine) ────────────────────

def record_comment(
    post_id: str,
    post_url: Optional[str],
    post_author: str,
    post_text: str,
    comment_text: str,
    target_group: str,
    matched_keyword: str,
    image_path: Optional[str],
    mode: str,
    status: str,
    error_message: Optional[str] = None
) -> int:
    """Records an autonomous comment placed under a Facebook group discussion."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO fb_comments (
                post_id, post_url, post_author, post_text, comment_text,
                target_group, matched_keyword, image_path, mode, status,
                error_message, commented_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            post_id, post_url, post_author, post_text, comment_text,
            target_group, matched_keyword, image_path, mode, status,
            error_message, now
        ))
        conn.commit()
        return cursor.lastrowid


def get_recent_comments(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns recent comments placed under discussions."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fb_comments ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_recent_comment_texts(limit: int = 40) -> List[str]:
    """Returns recent comment texts for deduplication and entropy checks."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT comment_text FROM fb_comments ORDER BY id DESC LIMIT ?", (limit,))
        return [row[0] for row in cursor.fetchall()]


def get_comments_today_count() -> int:
    """Returns number of comments made today (UTC) to strictly honor daily limits."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM fb_comments WHERE status = 'success' AND mode = 'live' AND commented_at LIKE ?",
            (f"{today_prefix}%",)
        )
        return cursor.fetchone()[0]


def is_post_commented(post_id: str, post_url: Optional[str] = None) -> bool:
    """Checks if we have already commented on this post ID or canonical URL."""
    if not post_id and not post_url:
        return False
    # Never match on search page URLs because all search results share the same search query URL
    valid_url = post_url if (post_url and "/search/" not in post_url) else None
    with _get_connection() as conn:
        cursor = conn.cursor()
        if post_id and valid_url:
            cursor.execute(
                "SELECT COUNT(*) FROM fb_comments WHERE (post_id = ? OR post_url = ?) AND status = 'success' AND mode = 'live'",
                (post_id, valid_url)
            )
        elif post_id:
            cursor.execute(
                "SELECT COUNT(*) FROM fb_comments WHERE post_id = ? AND status = 'success' AND mode = 'live'",
                (post_id,)
            )
        elif valid_url:
            cursor.execute(
                "SELECT COUNT(*) FROM fb_comments WHERE post_url = ? AND status = 'success' AND mode = 'live'",
                (valid_url,)
            )
        else:
            return False
        return cursor.fetchone()[0] > 0


def is_author_recently_commented(author: str, hours: int = 24) -> bool:
    """Checks if we have commented on any post by this author within the given hours in live mode."""
    if not author or author.lower() in ("trader", "unknown"):
        return False
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM fb_comments WHERE LOWER(post_author) = LOWER(?) AND status = 'success' AND mode = 'live' AND commented_at >= ?",
            (author.strip(), cutoff)
        )
        return cursor.fetchone()[0] > 0


def save_scanned_post(
    post_id: str,
    author: str,
    content: str,
    matched_keyword: str,
    url: Optional[str],
    target_group: str,
    status: str = "scanned"
):
    """Saves a discovered discussion post."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO fb_scanned_posts (
                post_id, author, content, matched_keyword, url, target_group, status, scanned_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (post_id, author, content, matched_keyword, url, target_group, status, now))
        conn.commit()


def get_scanned_posts(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns recent scanned discussion posts."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fb_scanned_posts ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


# ── Metrics & Logs ──────────────────────────────────────────────────────────

def get_recent_logs(limit: int = 100) -> List[Dict[str, Any]]:
    """Returns recent log entries in chronological order (oldest to newest)."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fb_logs ORDER BY id DESC LIMIT ?", (limit,))
        rows = [dict(row) for row in cursor.fetchall()]
        rows.reverse()
        return rows


def get_stats() -> Dict[str, Any]:
    """Returns combined post, comment, and scanning metrics."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM fb_posts")
        total_posts = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM fb_posts WHERE status = 'success'")
        successful_posts = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fb_comments")
        total_comments = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM fb_comments WHERE status = 'success'")
        successful_comments = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM fb_comments WHERE status = 'failed'")
        failed_comments = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fb_scanned_posts")
        total_scanned = cursor.fetchone()[0]

        comments_today = get_comments_today_count()
        posts_today = get_posts_today_count()

        return {
            "total_posts": total_posts,
            "successful_posts": successful_posts,
            "posts_today": posts_today,
            "total_comments": total_comments,
            "successful_comments": successful_comments,
            "failed_comments": failed_comments,
            "comments_today": comments_today,
            "total_scanned": total_scanned,
        }
