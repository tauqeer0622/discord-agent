import os
import re
import json
import random
import urllib.request
from typing import Optional, Dict, Any

from telegram_engine.config import TELEGRAM_INVITE_LINK


GREETINGS = [
    "Hey {name}!",
    "Hi {name},",
    "Hello {name}!",
    "Hey there {name},",
    "Hi {name} —"
]

CONTEXT_OPENERS = [
    "saw you in the {group} group.",
    "noticed we're both in {group}.",
    "came across your profile in {group}.",
    "spotted you in the {group} community."
]

QUESTIONS = [
    "How's your trading going this week with all this market volatility?",
    "Are you mostly trading crypto or focusing on forex / index setups lately?",
    "What pairs or setups are you watching for the session today?",
    "Do you trade with technical price action or follow macro news catalysts?",
    "Just curious—are you actively day trading or mostly holding spot positions right now?",
    "Wanted to connect with fellow active traders—catching any clean moves on BTC or Gold today?",
    "Are you trading futures or mostly spot and options right now?"
]


class TelegramOutreachGenerator:
    """
    2-Step Anti-Spam Telegram DM Synthesizer for SpikeSignals / BR Axis:
    - Step 1 (Icebreaker): Strictly ZERO links/URLs. Unique per user via Gemini AI or trading spintax.
    - Step 2 (Invite Link): Sent ONLY after the recipient replies to Step 1 (mutual chat, safe from PeerFloodError).
    """

    def _strip_urls(self, text: str) -> str:
        """Hard safety strip: Step 1 cold DMs must NEVER contain links or invite URLs."""
        cleaned = re.sub(r'https?://\S+', '', text)
        cleaned = re.sub(r'www\.\S+', '', cleaned)
        cleaned = re.sub(r'(?:t\.me|discord\.gg|bit\.ly)/\S+', '', cleaned)
        cleaned = re.sub(r'\b[a-zA-Z0-9-]+\.(?:com|org|io|gg|me|co|app|xyz|link|net)\b\S*', '', cleaned, flags=re.IGNORECASE)
        return re.sub(r'\s+', ' ', cleaned).strip()

    def _clean_group_name(self, source_channel: str) -> str:
        if not source_channel:
            return "crypto & trading"
        cleaned = source_channel.replace("@", "").replace("https://t.me/", "").strip()
        # Clean trailing descriptors if too long
        return cleaned[:35] if cleaned else "crypto & trading"

    def _clean_first_name(self, first_name: str, username: str) -> str:
        if first_name and first_name.strip():
            part = first_name.strip().split()[0]
            alpha = re.sub(r'[^a-zA-Z0-9]', '', part)
            if len(alpha) >= 2:
                return part
        return username.lstrip("@") if username else "there"

    def generate_step1_icebreaker(self, user: Dict[str, Any]) -> str:
        """Generates a unique, zero-link Step 1 icebreaker referencing the user's name and trading group."""
        name = self._clean_first_name(user.get("first_name", ""), user.get("username", ""))
        group = self._clean_group_name(user.get("source_channel", ""))
        intent = user.get("intent_tags", "crypto_trader")

        gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        if gemini_key:
            try:
                ai_msg = self._generate_with_gemini(name, group, intent, gemini_key)
                if ai_msg and 20 <= len(ai_msg) <= 220:
                    return self._strip_urls(ai_msg)
            except Exception:
                pass

        greeting = random.choice(GREETINGS).format(name=name)
        opener = random.choice(CONTEXT_OPENERS).format(group=group)
        question = random.choice(QUESTIONS)
        msg = f"{greeting} {opener} {question}"
        return self._strip_urls(msg)

    def generate_step2_invite(self, user: Dict[str, Any], invite_link: Optional[str] = None) -> str:
        """Generates Step 2 follow-up containing the invite link after the user replies."""
        link = (invite_link or TELEGRAM_INVITE_LINK or "https://spikesignals.com").strip()
        name = self._clean_first_name(user.get("first_name", ""), user.get("username", ""))
        templates = [
            f"Awesome, thanks for getting back to me {name}! Here is the private Discord community for live setups & spike signals: {link} — feel free to drop by anytime.",
            f"Nice to connect {name}! Since you're active in the markets, thought you might like our live signals & trade breakdown channel: {link}",
            f"Appreciate the reply {name}! You can check out the community & trade plans here: {link} — wishing you green trades this week!"
        ]
        return random.choice(templates)

    def _generate_with_gemini(self, name: str, group: str, intent: str, api_key: str) -> Optional[str]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        prompt = (
            f"Write a short, friendly, casual 1-to-2 sentence Telegram DM icebreaker to {name}, "
            f"whom I saw in the '{group}' Telegram trading group (focus: {intent}).\n"
            f"Strict Rules:\n"
            f"- Ask a brief friendly question about their trading setups or market action.\n"
            f"- Sound like a normal fellow trader / peer.\n"
            f"- ABSOLUTELY NO links, NO URLs, NO sales pitch, NO corporate jargon.\n"
            f"- Under 28 words."
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.85, "maxOutputTokens": 60}
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip().strip('"')


outreach_generator = TelegramOutreachGenerator()
