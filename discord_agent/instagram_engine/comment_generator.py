import os
import random
import re
from typing import Optional, List

try:
    from .config import config
    from .database import add_log, get_recent_comment_texts
except (ImportError, ValueError):
    from config import config
    from database import add_log, get_recent_comment_texts

try:
    from curated_comments import CURATED_TRADER_COMMENTS, get_random_curated_comment
except ImportError:
    try:
        from ..curated_comments import CURATED_TRADER_COMMENTS, get_random_curated_comment
    except ImportError:
        CURATED_TRADER_COMMENTS = [
            "Wild move today, let's see if support actually holds on the retest.",
            "Spot on. The fakeouts lately have been brutal for anyone rushing in early.",
            "Clean structure on the 4H chart. Watching spot volume closely here.",
            "Tough zone right here, lot of trapped positions from that previous wick.",
            "Definite liquidity sweep on that wick, curious to see if buyers defend this level."
        ]
        def get_random_curated_comment(recent_history=None):
            return random.choice(CURATED_TRADER_COMMENTS)


class InstagramCommentGenerator:
    """
    Generates authentic, high-value reactions to Instagram trading, crypto, and stock market posts.
    Selects from the curated trader messages pool with strict anti-repetition protection.
    Guarantees 100% link-free, markdown-clean plain text tailored for Instagram comments.
    """

    def __init__(self):
        self._recent_comments_cache: List[str] = []

    def generate(self, post_caption: str, author: str, hashtag: str = "") -> str:
        clean_text = self._sanitize_text(post_caption)
        recent_history = self._get_recent_history()

        # Select from verified curated trader advice pool
        chosen_comment = get_random_curated_comment(recent_history)
        clean_comment = self._clean_for_instagram(chosen_comment)
        self._record_generated(clean_comment)
        add_log("INFO", f"Selected curated comment for Instagram Reel by @{author}: \"{clean_comment[:40]}...\"")
        return clean_comment

    def _sanitize_text(self, text: str) -> str:
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'www\.\S+', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _clean_for_instagram(self, text: str) -> str:
        """Strips markdown bold/italics and URLs so comments read naturally on Instagram."""
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)  # **bold** -> bold
        text = re.sub(r'\*([^*]+)\*', r'\1', text)      # *italic* -> italic
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text) # [text](url) -> text
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'www\.\S+', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _get_recent_history(self) -> List[str]:
        try:
            db_history = get_recent_comment_texts(limit=40)
        except Exception:
            db_history = []
        combined = list(db_history) + list(self._recent_comments_cache)
        return combined[-40:]

    def _record_generated(self, comment: str):
        self._recent_comments_cache.append(comment)
        if len(self._recent_comments_cache) > 40:
            self._recent_comments_cache.pop(0)


generator = InstagramCommentGenerator()
