"""
Facebook Autonomous Growth Engine
Distributes daily market cards, comments on active trading discussions matching keywords,
and funnels traders into VIP Discord with anti-spam pacing and checkpoint protection.
"""

from .config import config, FacebookConfig
from .database import (
    add_log,
    record_post,
    get_recent_posts,
    record_comment,
    get_recent_comments,
    get_scanned_posts,
    get_recent_logs,
    get_stats,
    get_posts_today_count,
    get_comments_today_count,
    has_image_been_posted,
)
from .browser_controller import controller, FacebookBrowserController
from .comment_generator import generator, FacebookCommentGenerator
from .engine import engine, FacebookEngine

__all__ = [
    "config",
    "FacebookConfig",
    "add_log",
    "record_post",
    "get_recent_posts",
    "record_comment",
    "get_recent_comments",
    "get_scanned_posts",
    "get_recent_logs",
    "get_stats",
    "get_posts_today_count",
    "get_comments_today_count",
    "has_image_been_posted",
    "controller",
    "FacebookBrowserController",
    "generator",
    "FacebookCommentGenerator",
    "engine",
    "FacebookEngine",
]
