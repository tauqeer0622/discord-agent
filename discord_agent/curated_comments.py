"""
curated_comments.py - High-Quality Curated Trader Messages Pool
Provides 50 authentic, human-like, non-spam comments for X and Facebook engines.
Eliminates AI token consumption while maintaining high engagement and anti-repetition variety.
"""

import random
import re
from typing import List, Optional

CURATED_TRADER_COMMENTS: List[str] = [
    # ── Market Structure & Key Levels (1-10) ──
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

    # ── Sessions, Volatility & Pacing (11-20) ──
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

    # ── Peer Discussion & Engaging Questions (21-30) ──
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

    # ── Discipline, Execution & Risk Management (31-40) ──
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

    # ── Order Flow, Momentum & Trend (41-50) ──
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


def get_random_curated_comment(recent_history: Optional[List[str]] = None) -> str:
    """
    Selects a random comment from the 50 curated trader messages pool,
    filtering out comments that have been used recently in the thread/database history
    to guarantee zero repetition.
    """
    if not recent_history:
        return random.choice(CURATED_TRADER_COMMENTS)

    # Normalize recent history to lower-case for comparison
    recent_set = {h.strip().lower() for h in recent_history if isinstance(h, str)}

    # Filter candidates that were not used in recent history
    fresh_candidates = [
        c for c in CURATED_TRADER_COMMENTS
        if c.strip().lower() not in recent_set
    ]

    # If all 50 comments were recently used (e.g. after 50 comments today),
    # pick from the older half of the recent window
    if not fresh_candidates:
        # Avoid the most recent 15 comments
        avoid_last_15 = {h.strip().lower() for h in recent_history[-15:] if isinstance(h, str)}
        fresh_candidates = [
            c for c in CURATED_TRADER_COMMENTS
            if c.strip().lower() not in avoid_last_15
        ]

    if not fresh_candidates:
        fresh_candidates = CURATED_TRADER_COMMENTS

    return random.choice(fresh_candidates)

