"""
YouTube Autonomous Live Chat & Growth Engine

Monitors configured YouTube channels in real-time. When a target channel goes live,
the engine connects to the live stream, analyzes current trading context and chat,
generates high-IQ remarks, and posts into the live chat with anti-spam pacing.
"""

from .config import config, YouTubeConfig
from .database import (
    add_log,
    record_stream_detected,
    mark_stream_ended,
    get_active_streams,
    get_recent_streams,
    record_chat_message,
    get_stream_messages_count,
    get_messages_today_count,
    get_recent_messages,
    get_recent_logs,
    get_stats,
    sync_monitored_channels,
    get_monitored_channels,
)
from .browser_controller import controller, YouTubeBrowserController
from .comment_generator import generator, YouTubeCommentGenerator
from .engine import engine, YouTubeEngine

__all__ = [
    "config",
    "YouTubeConfig",
    "add_log",
    "record_stream_detected",
    "mark_stream_ended",
    "get_active_streams",
    "get_recent_streams",
    "record_chat_message",
    "get_stream_messages_count",
    "get_messages_today_count",
    "get_recent_messages",
    "get_recent_logs",
    "get_stats",
    "sync_monitored_channels",
    "get_monitored_channels",
    "controller",
    "YouTubeBrowserController",
    "generator",
    "YouTubeCommentGenerator",
    "engine",
    "YouTubeEngine",
]
