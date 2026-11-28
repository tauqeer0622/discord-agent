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
            "Definite liquidity sweep on that wick, curious to see if buyers defend this level.",
            "Agreed, definitely not chasing green candles into major resistance.",
            "Solid technical level. A clean retest and confirmation would make this a prime setup.",
            "Watching this exact range closely. Breakout or another sweep?",
            "Still holding support nicely, but definitely keeping stop losses tight.",
            "That rejection at resistance was violent. Watching how buyers react on the pullback.",
            "Crazy volatility this week. Definitely waiting for the daily close before entering.",
            "Solid chart, let's see how the upcoming session opens up the order book.",
            "Volume is looking decent today, hopefully we get a clean breakout.",
            "Patience is definitely edge in this chop. Sitting on hands for now.",
            "Great observation. Weekly candle close will tell the real story here.",
            "London session set the tone, now waiting to see what New York does with it.",
            "The spread has been wild around news releases today, staying disciplined.",
            "Choppy price action all morning. Better to preserve capital than force trades.",
            "That sudden momentum caught a lot of retail off guard. Nice breakdown.",
            "Funding rates are looking pretty wild, expecting some chop before any real trend.",
            "Interesting setup here. Where do you see invalidation if it breaks down?",
            "Nice analysis! Are you looking for a continuation or playing the range bounds?",
            "Good call on this level. Do you see higher timeframe confluence here?",
            "Curious what timeframe you rely on most for confirming this entry?",
            "Solid perspective. Do you think we sweep the lows first before pushing higher?",
            "Interesting risk-to-reward ratio here. What's your target on this leg?",
            "Makes sense. How are you managing risk if market volatility spikes at the open?",
            "Well spotted. Are you trailing stops or taking partial profits along the way?",
            "Good insight. Let's see if open interest supports this push.",
            "Strong setup. Are you waiting for a volume spike before pulling the trigger?",
            "Preserving capital in this market is half the battle. Good discipline.",
            "Risk management first, always. The chart looks promising if it respects key levels.",
            "Patience pays off. Waiting for the market to come to my levels instead of chasing.",
            "Execution is everything when price is moving this fast. Keeping it simple.",
            "Too many people overcomplicate charts. Clean price action and key levels tell the story.",
            "Sticking strictly to the plan today. No FOMO, just clean execution.",
            "Let the setup come to you. High probability zones only.",
            "Risk defined, setup planned. Now letting the market do its thing.",
            "Great reminder to stay patient and let the price confirm direction.",
            "Consistency over home runs. Taking what the market gives today.",
            "Order flow is showing strong absorption at the lows. Watching closely.",
            "Buyers stepping up right at the demand block. Let's see if follow-through holds.",
            "That quick bounce off support was textbook. Let's see if bulls can sustain it.",
            "Momentum starting to shift nicely here, but still watching the reaction at supply.",
            "Volume delta turning positive here. Could be gearing up for a decent expansion.",
            "Definite accumulation signs on lower timeframes. Nice charting.",
            "Tight consolidation right beneath resistance usually leads to explosive moves.",
            "Watching for a clear break and retest before sizing in.",
            "Sharp reaction from that key level. Trend remains intact for now.",
            "Respect the trend until proven otherwise. Solid breakdown of the current structure."
        ]
        def get_random_curated_comment(recent_history=None):
            return random.choice(CURATED_TRADER_COMMENTS)


class FacebookCommentGenerator:
    """
    Generates authentic, high-value, human-like reactions to Facebook financial group discussions.
    Selects from the 50 curated trader messages pool randomly with anti-repetition protection.
    Eliminates AI token consumption while keeping discussions natural and engaging.
    AI generation is only invoked if USE_AI_COMMENTS=true is explicitly set in .env.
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
                    if ai_comment and 15 <= len(ai_comment) <= 220:
                        if not self._is_too_similar(ai_comment, recent_history):
                            self._record_generated(ai_comment)
                            add_log("INFO", f"Generated AI comment for Facebook discussion by {author}")
                            return ai_comment
                except Exception as e:
                    add_log("WARN", f"Facebook LLM generation attempt {attempt + 1} notice: {str(e)[:80]}")

        # 2. Curated Trader Messages Pool (30-50 messages, zero token burn, anti-repetition)
        chosen_comment = get_random_curated_comment(recent_history)
        self._record_generated(chosen_comment)
        add_log("INFO", f"Selected curated trader comment for Facebook discussion by {author}: \"{chosen_comment[:42]}...\"")
        return chosen_comment

    def _sanitize_text(self, text: str) -> str:
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _get_recent_history(self) -> List[str]:
        try:
            db_history = get_recent_comment_texts(limit=40)
        except Exception:
            db_history = []
        combined = list(set(self._recent_comments_cache[-30:] + db_history))
        return combined

    def _record_generated(self, comment: str):
        self._recent_comments_cache.append(comment)
        if len(self._recent_comments_cache) > 60:
            self._recent_comments_cache.pop(0)

    def _is_too_similar(self, new_comment: str, history: List[str]) -> bool:
        if not history:
            return False
        new_words = set(re.findall(r'\b\w+\b', new_comment.lower()))
        if len(new_words) < 4:
            return False

        for past in history:
            past_words = set(re.findall(r'\b\w+\b', past.lower()))
            if not past_words:
                continue
            intersection = new_words.intersection(past_words)
            union = new_words.union(past_words)
            similarity = len(intersection) / len(union) if union else 0.0
            if similarity > 0.65:
                return True
        return False

    def _generate_with_llm(self, text: str, author: str, keyword: str, api_key: str) -> Optional[str]:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        prompt = f"""You are a real market trader scrolling Facebook and leaving a quick, natural comment on this post:
Post Author: {author}
Post text: "{text}"
Topic: {keyword or 'crypto/stocks/trading'}

Write a SINGLE short, authentic, conversational comment (8 to 22 words max).

CRITICAL ANTI-SPAM & ANTI-BOT RULES:
1. Speak like a real person in the comments, NOT a formal financial analyst or AI assistant.
2. Vary your style naturally:
   - Relatable reaction: "Wild prediction haha, let's see if support holds first."
   - Casual agreement/disagreement: "Spot on, the fakeouts this week have been brutal."
   - Engaging question: "Interesting setup! Where's your invalidation level if this drops?"
   - Grounded observation: "Sitting on hands until the daily close confirms. Choppy waters."
3. STRICTLY FORBIDDEN WORDS & PATTERNS:
   - NO AI boilerplate: "It's interesting to see...", "While [claim] is a bold claim...", "One must consider..."
   - NO repetitive jargon: "liquidity trends", "volume absorption", "macro catalysts", "discipline is key"
   - NO self-promotion or calls to action: NEVER mention "profile", "bio", "timeline", "signals", "card", "SpikeSignals", or links.
4. Format: Natural, casual punctuation. Max 1 emoji or none. No quotes around the comment.
"""
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=50,
            temperature=0.85,
        )
        content = response.choices[0].message.content.strip()
        content = content.strip('"\'')
        return content

    def _generate_with_dynamic_templates(self, text: str, author: str, keyword: str) -> str:
        natural_comments = [
            "Wild move today, let's see if support actually holds on the retest.",
            "Crazy volatility this week. Definitely waiting for the daily close before entering.",
            "Spot on. The fakeouts lately have been brutal for anyone rushing in early.",
            "Interesting setup here. Where do you see invalidation if it breaks down?",
            "Patience is definitely edge in this chop. Sitting on hands for now.",
            "Volume is looking decent today, hopefully we get a clean breakout.",
            "Tough zone right here, lot of trapped positions from the previous wick.",
            "Agreed, not chasing green candles into major resistance.",
            "Solid chart, let's see how the upcoming session opens up the order book.",
            "Watching this exact range closely. Breakout or another sweep?",
            "Still holding support nicely, but definitely keeping stop losses tight.",
            "Great observation. Weekly candle close will tell the real story here."
        ]
        return random.choice(natural_comments)


generator = FacebookCommentGenerator()

def generate_comment(post_text: str, author: str = "Trader", keyword: str = "") -> str:
    return generator.generate(post_text, author, keyword)
