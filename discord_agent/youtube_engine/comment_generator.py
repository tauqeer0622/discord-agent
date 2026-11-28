"""
comment_generator.py - High-Visibility YouTube Live Chat SpikeSignals Promotional Generator

Crafts eye-catching, attractive, high-converting live chat messages promoting the
"SpikeSignals" app directly to active traders in live stream chats.
Uses 30 curated, high-converting humanized messages focusing on breaking news
and seeing stock/market performance in advance, with zero OpenAI token burn.
"""

import logging
import random
from typing import List, Optional

from .database import get_recent_message_texts

logger = logging.getLogger("youtube_engine.comment_generator")


# ── Curated 30 High-Converting Humanized Messages ───────────────────────────
# Focused on breaking market & stock news, seeing performance in advance,
# brand badges, and Google search CTA (zero Discord mentions).
CURATED_LIVE_MESSAGES = [
    # ── News & Catalysts in Advance ──
    "⚡【SPIKESIGNALS APP】Saw that headline reaction in advance on the app before CNBC even reported it 🚀",
    "📊 [SpikeSignals App] News catalyst flashed 3 mins in advance on the tape. Anyone else catch that? 🟢",
    "🎯 ⦗SpikeSignals⦘ App tracks breaking market news and stock performance in advance. Saved my trade today!",
    "🟢 ❮SpikeSignals App❯ Breaking macro news flagged in advance before the candle dropped 📉",
    "⚡【SPIKESIGNALS APP】Stock earnings sentiment and tape performance predicted in advance. Pure edge 💡",
    "💡 [SpikeSignals App] Catch market-moving news and volume spikes in advance. Look it up on Google ⚡",
    "🔥 ⦗SpikeSignals⦘ News catalyst popped on the app 2 mins before the streamer noticed 🎯",
    "📊 ❮SpikeSignals App❯ Real-time stock news radar spots the institutional move in advance 📈",
    "⚡【SPIKESIGNALS APP】Market news broke and the app flagged the tape reaction in advance 💡",
    "🟢 [SpikeSignals App] Tracking breaking financial news & stock performance in advance 24/7 🚀",

    # ── Stock & Market Performance in Advance ──
    "🎯 ⦗SpikeSignals⦘ App projected that stock volume surge in advance. Clean breakout! 🔥",
    "⚡【SPIKESIGNALS APP】Pre-market stock movers and news catalysts flagged in advance 🟢",
    "📊 [SpikeSignals] Whale positioning ahead of the stock news release. App called the pump early!",
    "💡 ❮SpikeSignals App❯ Projected index performance in advance before the opening bell 📈",
    "🔥 ⦗SpikeSignals⦘ Best app for tracking stock news & momentum in advance while watching live streams",
    "⚡【SPIKESIGNALS APP】Stock volume performance signaled in advance. Don't trade the news blind 📉",
    "🟢 [SpikeSignals App] News anomaly alert fired 90 seconds in advance. Textbook trade 🎯",
    "📊 ⦗SpikeSignals⦘ Catching sector rotation and stock performance in advance is a game changer 🚀",
    "💡 【SPIKESIGNALS APP】Economic data drop predicted on the flow radar in advance. Solid app!",
    "🎯 ❮SpikeSignals App❯ Breaking market headlines and tape flow tracked in advance 🟢",

    # ── Direct App CTAs (Search on Google) ──
    "⚡【SPIKESIGNALS APP】Check out latest stock news and performance in advance. Search SpikeSignals on Google 💡",
    "📊 [SpikeSignals App] Want market news and volume moves in advance? Search SpikeSignals on Google 🚀",
    "🎯 ⦗SpikeSignals⦘ Real-time stock news scanner and performance radar. Look up SpikeSignals on Google 🟢",
    "🟢 ❮SpikeSignals App❯ Stop reacting late to news. Search SpikeSignals on Google to see moves in advance",
    "🔥 【SPIKESIGNALS APP】Track fast stock news & institutional performance in advance on Google 📈",
    "💡 [SpikeSignals App] Get stock catalysts and breakout alerts in advance. Search SpikeSignals on Google ⚡",
    "📊 ⦗SpikeSignals⦘ The best app for real-time market news and performance in advance. Search on Google 🤝",
    "⚡【SPIKESIGNALS APP】Breaking trading news and volume anomalies in advance. Look up SpikeSignals on Google 🎯",
    "🟢 [SpikeSignals App] See stock performance & order flow in advance. Search SpikeSignals on Google 🚀",
    "🎯 ❮SpikeSignals App❯ Catch news spikes in advance before retail reacts. Just search SpikeSignals on Google 💡"
]


class YouTubeCommentGenerator:
    def __init__(self):
        pass

    def generate_live_chat(
        self,
        stream_title: str = "",
        channel_name: str = "",
        recent_chat_messages: Optional[List[str]] = None
    ) -> str:
        """
        Selects a random promotional message from the curated 30-message bank,
        avoiding immediate repeats from recent history. Zero OpenAI token consumption.
        """
        recent_sent = get_recent_message_texts(limit=15)

        # Filter out messages sent in the last 6 posts to ensure natural variety
        available = [m for m in CURATED_LIVE_MESSAGES if m not in recent_sent[-6:]]
        if not available:
            return random.choice(CURATED_LIVE_MESSAGES)

        return random.choice(available)


generator = YouTubeCommentGenerator()
