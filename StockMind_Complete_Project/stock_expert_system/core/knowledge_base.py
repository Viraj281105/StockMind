"""
Knowledge Base for Stock Market Expert System
Contains all trading rules with priorities, conditions, and explanations.
This is the core of the expert system — the encoded domain knowledge.
"""

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class Rule:
    """Represents a single rule in the knowledge base."""
    id: str
    name: str
    condition: Callable[[dict], bool]
    conclusion: str          # BUY / SELL / HOLD
    priority: int            # Higher = more important (used in conflict resolution)
    confidence_boost: float  # Adds to ML confidence when fired (0.0 - 1.0)
    explanation: str         # Human-readable reason


# ─────────────────────────────────────────────────────────────────────────────
# RULE DEFINITIONS
# Priority scale: 100 = critical override, 50 = strong signal, 20 = supporting
# ─────────────────────────────────────────────────────────────────────────────

KNOWLEDGE_BASE: list[Rule] = [

    # ── HOLD RULES (highest priority — safety first) ──────────────────────────
    Rule(
        id="R01",
        name="High Volatility Hold",
        condition=lambda d: d["volatility"] > 0.045,
        conclusion="HOLD",
        priority=100,
        confidence_boost=0.90,
        explanation="Market volatility is extremely high (>4.5% daily std). Entering a position now carries excessive risk."
    ),
    Rule(
        id="R02",
        name="Neutral RSI Hold",
        condition=lambda d: 45 <= d["rsi"] <= 55 and d["macd_cross"] == 0,
        conclusion="HOLD",
        priority=60,
        confidence_boost=0.55,
        explanation="RSI is in neutral zone (45–55) with no MACD crossover. Market lacks clear directional momentum."
    ),

    # ── STRONG BUY RULES ───────────────────────────────────────────────────────
    Rule(
        id="R03",
        name="Oversold RSI + Uptrend",
        condition=lambda d: d["rsi"] < 30 and d["trend"] == 1,
        conclusion="BUY",
        priority=90,
        confidence_boost=0.85,
        explanation=f"RSI is in oversold territory (<30), indicating a potential reversal. Combined with an active uptrend, this is a classic BUY signal."
    ),
    Rule(
        id="R04",
        name="RSI Oversold + Bullish MACD Cross",
        condition=lambda d: d["rsi"] < 35 and d["macd_cross"] == 1,
        conclusion="BUY",
        priority=85,
        confidence_boost=0.80,
        explanation="RSI below 35 (oversold) and MACD crossed above signal line — dual confirmation of bullish momentum building."
    ),
    Rule(
        id="R05",
        name="Price at Lower Bollinger Band + Volume Spike",
        condition=lambda d: d["bb_position"] < 0.15 and d["volume_spike"] == 1,
        conclusion="BUY",
        priority=80,
        confidence_boost=0.75,
        explanation="Price is near the lower Bollinger Band with a volume spike — buyers stepping in at support with conviction."
    ),
    Rule(
        id="R06",
        name="Golden Cross (SMA20 > SMA50)",
        condition=lambda d: d["trend"] == 1 and d["price_vs_sma"] > 0.01,
        conclusion="BUY",
        priority=70,
        confidence_boost=0.65,
        explanation="Short-term moving average (SMA20) is above the long-term (SMA50) — a 'golden cross' signaling a sustained uptrend."
    ),
    Rule(
        id="R07",
        name="Mild Oversold + Uptrend",
        condition=lambda d: 30 <= d["rsi"] < 40 and d["trend"] == 1 and d["volume_spike"] == 1,
        conclusion="BUY",
        priority=55,
        confidence_boost=0.60,
        explanation="RSI approaching oversold zone in an uptrend with increased volume — a moderate BUY signal."
    ),

    # ── STRONG SELL RULES ──────────────────────────────────────────────────────
    Rule(
        id="R08",
        name="Overbought RSI + Downtrend",
        condition=lambda d: d["rsi"] > 70 and d["trend"] == -1,
        conclusion="SELL",
        priority=90,
        confidence_boost=0.85,
        explanation="RSI is overbought (>70) and the trend has turned downward — classic SELL signal indicating exhaustion."
    ),
    Rule(
        id="R09",
        name="RSI Overbought + Bearish MACD Cross",
        condition=lambda d: d["rsi"] > 65 and d["macd_cross"] == -1,
        conclusion="SELL",
        priority=85,
        confidence_boost=0.80,
        explanation="RSI above 65 (approaching overbought) and MACD crossed below signal line — bearish momentum confirmed."
    ),
    Rule(
        id="R10",
        name="Price at Upper Bollinger Band + Volume Spike",
        condition=lambda d: d["bb_position"] > 0.85 and d["volume_spike"] == 1,
        conclusion="SELL",
        priority=80,
        confidence_boost=0.75,
        explanation="Price is near the upper Bollinger Band with a volume spike — distribution pattern, sellers taking profits."
    ),
    Rule(
        id="R11",
        name="Death Cross (SMA20 < SMA50)",
        condition=lambda d: d["trend"] == -1 and d["price_vs_sma"] < -0.01,
        conclusion="SELL",
        priority=70,
        confidence_boost=0.65,
        explanation="Short-term moving average (SMA20) fell below long-term (SMA50) — a 'death cross', signaling sustained downtrend."
    ),
    Rule(
        id="R12",
        name="Mild Overbought + Downtrend",
        condition=lambda d: 60 < d["rsi"] <= 70 and d["trend"] == -1 and d["volume_spike"] == 1,
        conclusion="SELL",
        priority=55,
        confidence_boost=0.58,
        explanation="RSI in overbought region within a downtrend, with volume spike. Moderate SELL signal."
    ),
]


def get_all_rules() -> list[Rule]:
    return KNOWLEDGE_BASE


def get_rules_by_conclusion(conclusion: str) -> list[Rule]:
    return [r for r in KNOWLEDGE_BASE if r.conclusion == conclusion]
