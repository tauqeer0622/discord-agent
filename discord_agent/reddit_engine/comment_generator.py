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


class RedditCommentGenerator:
    """
    Generates authentic, high-value reactions to Reddit trading & financial market discussions.
    Selects from the 50 curated trader messages pool randomly with anti-repetition protection.
    Zero token cost by default; LLM generation only if USE_AI_COMMENTS=true is explicitly set.
    """

    def __init__(self):
        self._recent_comments_cache: List[str] = []

    def generate(self, post_text: str, author: str, keyword: str = "") -> str:
        clean_text = self._sanitize_text(post_text)
        recent_history = self._get_recent_history()
        use_ai = os.getenv("USE_AI_COMMENTS", "false").lower() in ("true", "1", "yes")

        # 1. Optional AI generation only if explicitly enabled in .env
        openai_key = getattr(config, "openai_api_key", None) or os.getenv("OPENAI_API_KEY", "")
        if use_ai and openai_key and openai_key.strip():
            for attempt in range(2):
                try:
                    ai_comment = self._generate_with_llm(clean_text, author, keyword, openai_key)
                    if ai_comment and 20 <= len(ai_comment) <= 280:
                        if not self._is_too_similar(ai_comment, recent_history):
                            self._record_generated(ai_comment)
                            add_log("INFO", f"Generated AI comment for Reddit trading discussion by u/{author}")
                            return ai_comment
                except Exception as e:
                    add_log("WARN", f"Reddit LLM generation attempt {attempt + 1} notice: {str(e)[:80]}")

        # 2. Curated Trader Messages Pool (Zero token burn, anti-repetition)
        chosen_comment = get_random_curated_comment(recent_history)
        self._record_generated(chosen_comment)
        add_log("INFO", f"Selected curated trader comment for Reddit discussion by u/{author}: \"{chosen_comment[:42]}...\"")
        return chosen_comment

    def _sanitize_text(self, text: str) -> str:
        # 1. Strip Markdown links [text](url) -> text
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        # 2. Strip standard URLs and web addresses
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'www\.\S+', '', text)
        text = re.sub(r'\b\w+\.(?:com|org|io|dev|ai|net|co|app)\b\S*', '', text, flags=re.IGNORECASE)
        # 3. Strip any mentions of company URL or brand links
        text = re.sub(r'myinterviewcopilot\.com|spikesignals|apextrading', '', text, flags=re.IGNORECASE)
        # 4. Collapse whitespace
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

    def _is_too_similar(self, new_comment: str, history: List[str]) -> bool:
        new_lower = new_comment.strip().lower()
        new_words = set(re.findall(r'\b\w{4,}\b', new_lower))
        if not new_words:
            return False

        for past in history:
            if not past:
                continue
            past_lower = past.strip().lower()
            if new_lower == past_lower:
                return True
            past_words = set(re.findall(r'\b\w{4,}\b', past_lower))
            if not past_words:
                continue
            overlap = len(new_words.intersection(past_words))
            jaccard = overlap / len(new_words.union(past_words))
            if jaccard > 0.60:
                return True
        return False

    def _generate_with_llm(self, post_text: str, author: str, keyword: str, api_key: str) -> Optional[str]:
        try:
            import urllib.request
            import json

            prompt = (
                f"You are an experienced, thoughtful trader and market analyst on Reddit (r/wallstreetbets, r/options, r/CryptoCurrency, r/Daytrading). "
                f"Write a brief, sharp, natural 1-2 sentence reaction comment to this discussion about '{keyword}'. "
                f"Focus on price action, volume flow, market structure, support/resistance, or disciplined risk management. "
                f"Sound like a genuine fellow trader. Absolutely NEVER pitch products, include links, or use corporate jargon. "
                f"Keep it under 200 characters.\n\n"
                f"Post by u/{author}: \"{post_text[:300]}\"\n\n"
                f"Comment:"
            )

            payload = {
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": "You are a concise, sharp financial trader on Reddit sharing organic market commentary."},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 100,
                "temperature": 0.7
            }

            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}"
                }
            )

            with urllib.request.urlopen(req, timeout=12) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                comment = res_data["choices"][0]["message"]["content"].strip().strip('"')
                return comment
        except Exception:
            return None


generator = RedditCommentGenerator()

