"""
Instagram Autonomous Growth Engine for BR Axis / SpikeSignals
Discovers and engages on active crypto, equities, forex, and technical analysis Reels & Posts.
Enforces human-like cadence, reading dwell emulation, and strict anti-ban circuit breakers.
"""

from .config import config, InstagramConfig
from .database import (
    add_log,
    record_comment,
    get_recent_comments,
    get_recent_comment_texts,
    get_comments_today_count,
    is_post_commented,
    is_author_recently_commented,
    save_scanned_post,
    get_scanned_posts,
    get_recent_logs,
    get_stats
)
from .browser_controller import controller, InstagramBrowserController
from .comment_generator import generator, InstagramCommentGenerator
from .engine import engine, InstagramEngine

get_status = engine.get_status

__all__ = [
    "config",
    "InstagramConfig",
    "add_log",
    "record_comment",
    "get_recent_comments",
    "get_recent_comment_texts",
    "get_comments_today_count",
    "is_post_commented",
    "is_author_recently_commented",
    "save_scanned_post",
    "get_scanned_posts",
    "get_recent_logs",
    "get_stats",
    "controller",
    "InstagramBrowserController",
    "generator",
    "InstagramCommentGenerator",
    "engine",
    "InstagramEngine",
    "get_status"
]
