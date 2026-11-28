"""
database.py - SQLite Persistence for YouTube Engine

Manages live stream records, chat messages sent, target channels, logs,
and daily quota tracking.
"""

import sqlite3
import os
import json
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from .config import config

logger = logging.getLogger("youtube_engine.database")


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes tables for YouTube engine tracking."""
    os.makedirs(os.path.dirname(os.path.abspath(config.db_path)), exist_ok=True)
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.execute("PRAGMA busy_timeout = 5000")

        # Detected Live Streams
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS yt_streams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT UNIQUE NOT NULL,
                channel_handle TEXT NOT NULL,
                stream_title TEXT,
                stream_url TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                messages_sent INTEGER NOT NULL DEFAULT 0
            )
        """)

        # Chat Messages Sent
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS yt_chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT NOT NULL,
                channel_handle TEXT NOT NULL,
                stream_title TEXT,
                message_text TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'live',
                status TEXT NOT NULL DEFAULT 'success',
                error_message TEXT,
                sent_at TEXT NOT NULL
            )
        """)

        # Configured Monitored Channels
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS yt_monitored_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_handle TEXT UNIQUE NOT NULL,
                channel_name TEXT,
                channel_url TEXT,
                is_active INTEGER NOT NULL DEFAULT 1,
                last_checked_at TEXT,
                last_live_at TEXT,
                created_at TEXT NOT NULL
            )
        """)

        # Operational Logs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS yt_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT,
                timestamp TEXT NOT NULL
            )
        """)

        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_yt_streams_status ON yt_streams(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_yt_chat_sent_at ON yt_chat_messages(sent_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_yt_chat_video_id ON yt_chat_messages(video_id)")

        conn.commit()


# ── Logging Operations ────────────────────────────────────────────────────────

def add_log(level: str, message: str, details: Optional[Any] = None):
    """Inserts a structured log into yt_logs and mirrors to Python logger."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    details_str = json.dumps(details) if details and not isinstance(details, str) else (details or "")
    
    log_func = getattr(logger, level.lower(), logger.info)
    log_func("%s | %s", message, details_str if details_str else "")

    try:
        with _get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO yt_logs (level, message, details, timestamp) VALUES (?, ?, ?, ?)",
                (level.upper(), message, details_str, now)
            )
            # Prune old logs keeping last 2000
            cursor.execute("DELETE FROM yt_logs WHERE id NOT IN (SELECT id FROM yt_logs ORDER BY id DESC LIMIT 2000)")
            conn.commit()
    except Exception as exc:
        logger.error("Failed to write to yt_logs: %s", exc)


def get_recent_logs(limit: int = 100) -> List[Dict[str, Any]]:
    """Returns most recent logs for the UI console."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM yt_logs ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


# ── Stream Tracking Operations ────────────────────────────────────────────────

def record_stream_detected(video_id: str, channel_handle: str, stream_title: str, stream_url: str) -> Dict[str, Any]:
    """Records or updates a detected active live stream."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM yt_streams WHERE video_id = ?", (video_id,))
        existing = cursor.fetchone()
        if existing:
            cursor.execute("""
                UPDATE yt_streams 
                SET last_seen_at = ?, status = 'active', stream_title = COALESCE(?, stream_title)
                WHERE video_id = ?
            """, (now, stream_title, video_id))
            conn.commit()
            return dict(existing)
        else:
            cursor.execute("""
                INSERT INTO yt_streams (video_id, channel_handle, stream_title, stream_url, status, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, ?, 'active', ?, ?)
            """, (video_id, channel_handle, stream_title, stream_url, now, now))
            conn.commit()
            cursor.execute("SELECT * FROM yt_streams WHERE video_id = ?", (video_id,))
            return dict(cursor.fetchone())


def mark_stream_ended(video_id: str):
    """Marks a live stream as ended."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE yt_streams SET status = 'ended', last_seen_at = ? WHERE video_id = ?", (now, video_id))
        conn.commit()


def get_active_streams() -> List[Dict[str, Any]]:
    """Returns all currently active live streams."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM yt_streams WHERE status = 'active' ORDER BY last_seen_at DESC")
        return [dict(row) for row in cursor.fetchall()]


def get_recent_streams(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns detected streams history with dashboard UI compatibility aliases."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM yt_streams ORDER BY id DESC LIMIT ?", (limit,))
        rows = []
        for r in cursor.fetchall():
            d = dict(r)
            d["video_title"] = d.get("stream_title") or "Live Trading Stream"
            d["channel_title"] = d.get("channel_handle") or "Creator"
            d["scanned_at"] = d.get("last_seen_at") or d.get("first_seen_at")
            d["comment_status"] = "monitoring" if d.get("status") == "active" else "ended"
            rows.append(d)
        return rows


# ── Chat Messages Operations ──────────────────────────────────────────────────

def record_chat_message(
    video_id: str,
    channel_handle: str,
    stream_title: str,
    message_text: str,
    mode: str = "live",
    status: str = "success",
    error_message: Optional[str] = None
) -> int:
    """Records a live chat message sent to a stream."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO yt_chat_messages (
                video_id, channel_handle, stream_title, message_text, mode, status, error_message, sent_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (video_id, channel_handle, stream_title, message_text, mode, status, error_message, now))
        
        # Increment stream message counter if successful
        if status == "success":
            cursor.execute("UPDATE yt_streams SET messages_sent = messages_sent + 1 WHERE video_id = ?", (video_id,))
        
        conn.commit()
        return cursor.lastrowid


def get_stream_messages_count(video_id: str) -> int:
    """Returns how many messages we've sent in this specific stream session."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM yt_chat_messages WHERE video_id = ? AND status = 'success'", (video_id,))
        return cursor.fetchone()[0]


def get_messages_today_count() -> int:
    """Returns total chat messages successfully sent today (UTC)."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM yt_chat_messages WHERE status = 'success' AND mode = 'live' AND sent_at LIKE ?",
            (f"{today_prefix}%",)
        )
        return cursor.fetchone()[0]


def get_recent_messages(limit: int = 50) -> List[Dict[str, Any]]:
    """Returns recently posted live chat messages for the dashboard with UI field aliases."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM yt_chat_messages ORDER BY id DESC LIMIT ?", (limit,))
        rows = []
        for r in cursor.fetchall():
            d = dict(r)
            # Dashboard UI field aliases
            d["channel_title"] = d.get("channel_handle") or "Creator"
            d["video_title"] = d.get("stream_title") or "Live Stream"
            d["comment_text"] = d.get("message_text") or ""
            d["commented_at"] = d.get("sent_at") or ""
            d["matched_query"] = d.get("mode") or "live_chat"
            d["video_url"] = f"https://www.youtube.com/watch?v={d.get('video_id')}" if d.get("video_id") else ""
            rows.append(d)
        return rows


def get_recent_message_texts(limit: int = 30) -> List[str]:
    """Returns recent message texts for deduplication and entropy checks."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT message_text FROM yt_chat_messages ORDER BY id DESC LIMIT ?", (limit,))
        return [row[0] for row in cursor.fetchall()]


# ── Channel Management Operations ─────────────────────────────────────────────

def sync_monitored_channels(channels: List[str]):
    """Syncs list of target channels from config into yt_monitored_channels table."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        for ch in channels:
            cursor.execute("""
                INSERT INTO yt_monitored_channels (channel_handle, is_active, created_at)
                VALUES (?, 1, ?)
                ON CONFLICT(channel_handle) DO UPDATE SET is_active = 1
            """, (ch, now))
        conn.commit()


def get_monitored_channels() -> List[Dict[str, Any]]:
    """Returns all monitored channels and their live status timestamps."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM yt_monitored_channels WHERE is_active = 1 ORDER BY channel_handle ASC")
        return [dict(row) for row in cursor.fetchall()]


def update_channel_status(channel_handle: str, is_live: bool):
    """Updates last checked and last live timestamps for a channel."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.cursor()
        if is_live:
            cursor.execute("""
                UPDATE yt_monitored_channels 
                SET last_checked_at = ?, last_live_at = ?
                WHERE channel_handle = ?
            """, (now, now, channel_handle))
        else:
            cursor.execute("""
                UPDATE yt_monitored_channels 
                SET last_checked_at = ?
                WHERE channel_handle = ?
            """, (now, channel_handle))
        conn.commit()


# ── Aggregate Stats ───────────────────────────────────────────────────────────

def get_stats() -> Dict[str, Any]:
    """Returns high-level statistics for the dashboard metrics cards."""
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM yt_chat_messages")
        total_messages = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM yt_chat_messages WHERE status = 'success'")
        successful_messages = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM yt_chat_messages WHERE status = 'success' AND mode = 'live' AND sent_at LIKE ?",
            (f"{today_prefix}%",)
        )
        messages_today = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM yt_streams WHERE status = 'active'")
        active_streams_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM yt_streams")
        total_streams_tracked = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM yt_monitored_channels WHERE is_active = 1")
        monitored_channels_count = cursor.fetchone()[0]

        return {
            "total_messages": total_messages,
            "successful_messages": successful_messages,
            "messages_today": messages_today,
            "active_streams_count": active_streams_count,
            "total_streams_tracked": total_streams_tracked,
            "monitored_channels_count": monitored_channels_count,
            # Dashboard UI compatibility aliases
            "total_scanned": total_streams_tracked,
            "comments_today": messages_today,
            "total_comments": successful_messages,
        }


# Auto-initialize DB schema on load
init_db()
