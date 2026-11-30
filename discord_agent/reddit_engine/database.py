import os
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reddit_data.db")


def _get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.execute("PRAGMA busy_timeout = 5000")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reddit_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subreddit TEXT NOT NULL,
                title TEXT NOT NULL,
                image_path TEXT,
                post_url TEXT,
                mode TEXT DEFAULT 'live',
                status TEXT NOT NULL,
                error_message TEXT,
                posted_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reddit_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT,
                post_url TEXT,
                post_author TEXT,
                post_text TEXT,
                comment_text TEXT NOT NULL,
                subreddit TEXT,
                matched_keyword TEXT,
                mode TEXT DEFAULT 'live',
                status TEXT NOT NULL,
                error_message TEXT,
                commented_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reddit_scanned_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT UNIQUE,
                author TEXT,
                content TEXT,
                matched_keyword TEXT,
                url TEXT,
                subreddit TEXT,
                status TEXT DEFAULT 'scanned',
                scanned_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reddit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)
        conn.commit()


init_db()


def add_log(level: str, message: str):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _get_connection() as conn:
        conn.cursor().execute(
            "INSERT INTO reddit_logs (timestamp, level, message) VALUES (?, ?, ?)",
            (now, level.upper(), message)
        )
        conn.commit()


# ── Standalone Post Operations (Legacy / Blueprint guides) ────────────────────

def record_post(
    subreddit: str,
    title: str,
    image_path: Optional[str],
    post_url: Optional[str],
    mode: str,
    status: str,
    error_message: Optional[str] = None
) -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reddit_posts (
                subreddit, title, image_path, post_url, mode, status,
                error_message, posted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            subreddit, title, image_path, post_url, mode, status,
            error_message, now
        ))
        conn.commit()
        return cursor.lastrowid


def get_recent_posts(limit: int = 50) -> List[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reddit_posts ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_posts_today_count() -> int:
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM reddit_posts WHERE status = 'success' AND mode = 'live' AND posted_at LIKE ?",
            (f"{today_prefix}%",)
        )
        return cursor.fetchone()[0]


def has_image_been_posted(image_path: str, subreddit: str) -> bool:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM reddit_posts WHERE image_path = ? AND subreddit = ? AND status = 'success'",
            (image_path, subreddit.strip().replace("r/", ""))
        )
        return cursor.fetchone()[0] > 0


# ── Comment & Discussion Engagement Operations ────────────────────────────────

def record_comment(
    post_id: str,
    post_url: Optional[str],
    post_author: str,
    post_text: str,
    comment_text: str,
    subreddit: str,
    matched_keyword: str,
    mode: str,
    status: str,
    error_message: Optional[str] = None
) -> int:
    """Records an autonomous comment placed under a Reddit discussion."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reddit_comments (
                post_id, post_url, post_author, post_text, comment_text,
                subreddit, matched_keyword, mode, status, error_message, commented_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            post_id, post_url, post_author, post_text, comment_text,
            subreddit, matched_keyword, mode, status, error_message, now
        ))
        conn.commit()
        return cursor.lastrowid


def get_recent_comments(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns recent comments placed under Reddit discussions."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reddit_comments ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_recent_comment_texts(limit: int = 40) -> List[str]:
    """Returns recent comment texts for deduplication and entropy checks."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT comment_text FROM reddit_comments ORDER BY id DESC LIMIT ?", (limit,))
        return [row[0] for row in cursor.fetchall()]


def get_comments_today_count() -> int:
    """Returns number of comments made today (UTC) to strictly honor daily quotas."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM reddit_comments WHERE status = 'success' AND mode = 'live' AND commented_at LIKE ?",
            (f"{today_prefix}%",)
        )
        return cursor.fetchone()[0]


def is_post_commented(post_id: str, post_url: Optional[str] = None, retry_failed_hours: int = 24) -> bool:
    """
    Checks if we have already commented on this post ID or canonical URL.
    - Permanently skips if already successfully commented.
    - Skips if an attempt recently failed, locked, or was rate-limited within retry_failed_hours (prevents infinite retry loops).
    """
    if not post_id and not post_url:
        return False
    recent_cutoff = (datetime.now(timezone.utc) - timedelta(hours=retry_failed_hours)).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        # 1. Permanently check successful live comments
        if post_id and post_url:
            cursor.execute(
                "SELECT COUNT(*) FROM reddit_comments WHERE (post_id = ? OR post_url = ?) AND status = 'success' AND mode = 'live'",
                (post_id, post_url)
            )
        elif post_id:
            cursor.execute(
                "SELECT COUNT(*) FROM reddit_comments WHERE post_id = ? AND status = 'success' AND mode = 'live'",
                (post_id,)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM reddit_comments WHERE post_url = ? AND status = 'success' AND mode = 'live'",
                (post_url,)
            )
        if cursor.fetchone()[0] > 0:
            return True

        # 2. Check recent failed/locked/rate-limited attempts in live mode to prevent endless re-targeting
        if post_id and post_url:
            cursor.execute(
                "SELECT COUNT(*) FROM reddit_comments WHERE (post_id = ? OR post_url = ?) AND mode = 'live' AND commented_at >= ?",
                (post_id, post_url, recent_cutoff)
            )
        elif post_id:
            cursor.execute(
                "SELECT COUNT(*) FROM reddit_comments WHERE post_id = ? AND mode = 'live' AND commented_at >= ?",
                (post_id, recent_cutoff)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM reddit_comments WHERE post_url = ? AND mode = 'live' AND commented_at >= ?",
                (post_url, recent_cutoff)
            )
        return cursor.fetchone()[0] > 0


def is_author_recently_commented(author: str, hours: int = 24) -> bool:
    """Checks if we have commented on any post by this author within the given hours in live mode."""
    if not author or author.lower() in ("candidate", "unknown", "[deleted]", "automoderator"):
        return False
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM reddit_comments WHERE LOWER(post_author) = LOWER(?) AND status = 'success' AND mode = 'live' AND commented_at >= ?",
            (author.strip(), cutoff)
        )
        return cursor.fetchone()[0] > 0


def save_scanned_post(
    post_id: str,
    author: str,
    content: str,
    matched_keyword: str,
    url: str,
    subreddit: str,
    status: str = "scanned"
) -> bool:
    """Saves a scanned post for history tracking and UI audit trail."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO reddit_scanned_posts (
                    post_id, author, content, matched_keyword, url, subreddit, status, scanned_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (post_id, author, content, matched_keyword, url, subreddit, status, now))
            conn.commit()
            return True
        except Exception:
            return False


def get_scanned_posts(limit: int = 50) -> List[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reddit_scanned_posts ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_recent_logs(limit: int = 100) -> List[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reddit_logs ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_stats() -> Dict[str, Any]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        total_posts = cursor.execute("SELECT COUNT(*) FROM reddit_posts WHERE status = 'success'").fetchone()[0]
        total_comments = cursor.execute("SELECT COUNT(*) FROM reddit_comments WHERE status = 'success'").fetchone()[0]
        total_scanned = cursor.execute("SELECT COUNT(*) FROM reddit_scanned_posts").fetchone()[0]
        pending_drafts = cursor.execute("SELECT COUNT(*) FROM reddit_comments WHERE status = 'pending_approval'").fetchone()[0]
        return {
            "total_posts": total_posts,
            "posts_today": get_posts_today_count(),
            "total_comments": total_comments,
            "comments_today": get_comments_today_count(),
            "total_scanned": total_scanned,
            "pending_drafts": pending_drafts
        }


# ── Human-in-the-Loop Review Queue (Draft Operations) ─────────────────────────

def create_reddit_draft(
    post_id: str,
    post_url: Optional[str],
    post_author: str,
    post_text: str,
    comment_text: str,
    subreddit: str,
    matched_keyword: str
) -> int:
    """Creates a draft comment awaiting human review on the dashboard."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reddit_comments (
                post_id, post_url, post_author, post_text, comment_text,
                subreddit, matched_keyword, mode, status, commented_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'draft', 'pending_approval', ?)
        """, (
            post_id, post_url, post_author, post_text, comment_text,
            subreddit, matched_keyword, now
        ))
        conn.commit()
        return cursor.lastrowid


def get_pending_reddit_draft_count() -> int:
    """Returns number of active pending drafts awaiting approval."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM reddit_comments WHERE status = 'pending_approval'")
        return cursor.fetchone()[0]


def get_pending_reddit_drafts(expiry_hours: int = 8) -> List[Dict[str, Any]]:
    """
    Returns all Reddit comments waiting for human approval.
    Automatically marks drafts older than expiry_hours as 'expired'.
    """
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(hours=expiry_hours)).strftime("%Y-%m-%d %H:%M:%S")

    with _get_connection() as conn:
        cursor = conn.cursor()
        # 1. Expire stale drafts
        cursor.execute(
            "UPDATE reddit_comments SET status = 'expired' WHERE status = 'pending_approval' AND commented_at < ?",
            (cutoff,)
        )
        conn.commit()

        # 2. Fetch active pending drafts
        cursor.execute("""
            SELECT * FROM reddit_comments
            WHERE status = 'pending_approval'
            ORDER BY id DESC
        """)
        rows = [dict(row) for row in cursor.fetchall()]

        # Calculate remaining time for display
        for r in rows:
            created_str = r.get("commented_at") or ""
            try:
                created_dt = datetime.strptime(created_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                age_seconds = (now - created_dt).total_seconds()
                remaining_seconds = max(0, (expiry_hours * 3600) - age_seconds)
                hrs = int(remaining_seconds // 3600)
                mins = int((remaining_seconds % 3600) // 60)
                r["time_left_str"] = f"{hrs}h {mins}m"
                r["expires_in_seconds"] = int(remaining_seconds)
            except Exception:
                r["time_left_str"] = f"{expiry_hours}h"
                r["expires_in_seconds"] = expiry_hours * 3600

        return rows


def get_approved_reddit_drafts() -> List[Dict[str, Any]]:
    """Fetches all drafts approved by user waiting to be posted to Reddit."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM reddit_comments
            WHERE status = 'approved'
            ORDER BY id ASC
        """)
        return [dict(row) for row in cursor.fetchall()]


def get_reddit_draft_by_id(comment_id: int) -> Optional[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reddit_comments WHERE id = ?", (comment_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def mark_reddit_draft_approved(comment_id: int, edited_text: Optional[str] = None) -> bool:
    """Marks a Reddit draft as approved, updating comment text if modified."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        clean_text = (edited_text or "").strip()
        if clean_text:
            cursor.execute(
                "UPDATE reddit_comments SET status = 'approved', comment_text = ? WHERE id = ? AND status = 'pending_approval'",
                (clean_text, comment_id)
            )
        else:
            cursor.execute(
                "UPDATE reddit_comments SET status = 'approved' WHERE id = ? AND status = 'pending_approval'",
                (comment_id,)
            )
        conn.commit()
        return cursor.rowcount > 0


def dismiss_reddit_draft(comment_id: int) -> bool:
    """Dismisses / rejects a Reddit draft."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE reddit_comments SET status = 'rejected' WHERE id = ? AND status = 'pending_approval'",
            (comment_id,)
        )
        conn.commit()
        return cursor.rowcount > 0


def update_reddit_comment_status(
    comment_id: int,
    status: str,
    error_message: Optional[str] = None,
    post_url: Optional[str] = None
) -> bool:
    """Updates the execution status of a comment (e.g. from approved to success or failed)."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        if post_url:
            cursor.execute("""
                UPDATE reddit_comments
                SET status = ?, mode = 'live', error_message = ?, post_url = ?, commented_at = ?
                WHERE id = ?
            """, (status, error_message, post_url, now, comment_id))
        else:
            cursor.execute("""
                UPDATE reddit_comments
                SET status = ?, mode = 'live', error_message = ?, commented_at = ?
                WHERE id = ?
            """, (status, error_message, now, comment_id))
        conn.commit()
        return cursor.rowcount > 0
