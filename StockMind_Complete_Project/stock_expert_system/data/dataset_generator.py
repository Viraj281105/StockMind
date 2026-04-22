"""
Dataset Generator for Stock Market Expert System
Generates synthetic training data for ML confidence model + provides live data utilities.
"""

import numpy as np
import pandas as pd
import random
from datetime import datetime, timedelta


def compute_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """Compute Relative Strength Index."""
    delta = prices.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)


def compute_macd(prices: pd.Series):
    """Compute MACD and Signal line."""
    ema12 = prices.ewm(span=12, adjust=False).mean()
    ema26 = prices.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    return macd, signal


def compute_bollinger_bands(prices: pd.Series, period: int = 20):
    """Compute Bollinger Bands."""
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    upper = sma + (2 * std)
    lower = sma - (2 * std)
    return upper, sma, lower


def label_decision(row) -> str:
    """Deterministic rule-based labeling for training data."""
    rsi = row["rsi"]
    macd_cross = row["macd_cross"]
    trend = row["trend"]
    volatility = row["volatility"]
    volume_spike = row["volume_spike"]

    if volatility > 0.05:
        return "HOLD"
    if rsi < 30 and trend == 1 and macd_cross >= 0:
        return "BUY"
    if rsi > 70 and trend == -1 and macd_cross <= 0:
        return "SELL"
    if rsi < 40 and volume_spike and trend == 1:
        return "BUY"
    if rsi > 60 and volume_spike and trend == -1:
        return "SELL"
    return "HOLD"


def generate_synthetic_dataset(n_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Generate realistic synthetic stock indicator dataset for ML training.
    Labels are deterministically assigned based on the same rules as the expert system,
    creating ground truth for the confidence scorer.
    """
    np.random.seed(seed)
    random.seed(seed)

    records = []
    for _ in range(n_samples):
        # Generate correlated indicators realistically
        base_trend = random.choice([-1, 0, 1])
        volatility = np.random.uniform(0.005, 0.08)

        # RSI - skewed toward extremes less often (realistic)
        rsi = np.clip(np.random.beta(5, 5) * 100 + np.random.normal(0, 8), 1, 99)

        # MACD cross: +1 bullish, -1 bearish, 0 neutral
        macd_cross = random.choice([-1, 0, 1])

        # Trend: +1 up, -1 down, 0 sideways
        trend = base_trend if random.random() > 0.2 else random.choice([-1, 0, 1])

        # Volume spike: more likely during trend moves
        volume_spike = random.random() < (0.4 if abs(trend) == 1 else 0.15)

        # Price above/below SMA
        price_vs_sma = np.random.normal(0 + trend * 0.01, 0.02)

        # Bollinger Band position: 0=lower, 1=upper
        bb_position = np.clip(np.random.normal(0.5 + trend * 0.1, 0.25), 0, 1)

        row = {
            "rsi": round(rsi, 2),
            "macd_cross": macd_cross,
            "trend": trend,
            "volatility": round(volatility, 4),
            "volume_spike": int(volume_spike),
            "price_vs_sma": round(price_vs_sma, 4),
            "bb_position": round(bb_position, 4),
        }
        row["label"] = label_decision(row)
        records.append(row)

    df = pd.DataFrame(records)
    return df


def get_indicators_from_history(hist: pd.DataFrame) -> dict:
    """
    Compute all indicators from a yfinance history DataFrame.
    Returns a dict of indicator values for the latest period.
    """
    close = hist["Close"].squeeze()
    volume = hist["Volume"].squeeze()

    rsi_series = compute_rsi(close)
    macd, signal = compute_macd(close)
    upper_bb, mid_bb, lower_bb = compute_bollinger_bands(close)

    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()

    latest_close = float(close.iloc[-1])
    latest_rsi = float(rsi_series.iloc[-1])
    latest_macd = float(macd.iloc[-1])
    latest_signal = float(signal.iloc[-1])
    latest_upper = float(upper_bb.iloc[-1])
    latest_lower = float(lower_bb.iloc[-1])
    latest_mid = float(mid_bb.iloc[-1])
    latest_sma20 = float(sma20.iloc[-1]) if not pd.isna(sma20.iloc[-1]) else latest_close
    latest_sma50 = float(sma50.iloc[-1]) if not pd.isna(sma50.iloc[-1]) else latest_close

    # Derived features
    macd_cross = 1 if latest_macd > latest_signal else -1
    trend = 1 if latest_sma20 > latest_sma50 else (-1 if latest_sma20 < latest_sma50 else 0)

    # Volatility: 14-day std of returns
    returns = close.pct_change().dropna()
    volatility = float(returns.tail(14).std()) if len(returns) >= 14 else 0.02

    # Volume spike: latest volume vs 20-day avg
    vol_avg = float(volume.tail(20).mean())
    latest_vol = float(volume.iloc[-1])
    volume_spike = int(latest_vol > vol_avg * 1.5)

    # Bollinger position (0=at lower, 1=at upper)
    bb_range = latest_upper - latest_lower
    bb_position = (latest_close - latest_lower) / bb_range if bb_range > 0 else 0.5

    # Price change metrics
    price_change_1d = float((close.iloc[-1] - close.iloc[-2]) / close.iloc[-2]) if len(close) >= 2 else 0
    price_change_5d = float((close.iloc[-1] - close.iloc[-6]) / close.iloc[-6]) if len(close) >= 6 else 0

    return {
        "close": round(latest_close, 2),
        "rsi": round(latest_rsi, 2),
        "macd": round(latest_macd, 4),
        "macd_signal": round(latest_signal, 4),
        "macd_cross": macd_cross,
        "sma20": round(latest_sma20, 2),
        "sma50": round(latest_sma50, 2),
        "upper_bb": round(latest_upper, 2),
        "lower_bb": round(latest_lower, 2),
        "mid_bb": round(latest_mid, 2),
        "trend": trend,
        "volatility": round(volatility, 4),
        "volume_spike": volume_spike,
        "bb_position": round(bb_position, 4),
        "price_vs_sma": round((latest_close - latest_sma20) / latest_sma20, 4),
        "price_change_1d": round(price_change_1d * 100, 2),
        "price_change_5d": round(price_change_5d * 100, 2),
        "volume": int(latest_vol),
        "volume_avg": int(vol_avg),
        # Full series for charting
        "_close_series": close,
        "_rsi_series": rsi_series,
        "_macd_series": macd,
        "_signal_series": signal,
        "_upper_bb": upper_bb,
        "_lower_bb": lower_bb,
        "_mid_bb": mid_bb,
        "_sma20": sma20,
        "_sma50": sma50,
    }


if __name__ == "__main__":
    df = generate_synthetic_dataset(2000)
    df.to_csv("/home/claude/stock_expert_system/data/training_data.csv", index=False)
    print(f"Generated {len(df)} samples")
    print(df["label"].value_counts())
    print(df.head())
