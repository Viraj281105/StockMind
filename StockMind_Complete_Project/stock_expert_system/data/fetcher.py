"""
Data Fetcher: Pulls live stock data via yfinance.
Includes fallback to synthetic data if network is unavailable.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def fetch_live_data(ticker: str, period: str = "3mo") -> tuple[pd.DataFrame | None, str]:
    """
    Fetch historical OHLCV data for a ticker.
    Returns (DataFrame, error_message). If error_message is empty, fetch succeeded.
    """
    try:
        import yfinance as yf
        stock = yf.Ticker(ticker.upper())
        hist = stock.history(period=period)
        if hist.empty:
            return None, f"No data found for ticker '{ticker}'. Check the symbol."
        if len(hist) < 30:
            return None, f"Insufficient data for '{ticker}' (need at least 30 days)."
        return hist, ""
    except Exception as e:
        return None, f"Failed to fetch data: {str(e)}"


def generate_fallback_data(ticker: str = "DEMO", days: int = 120,
                           seed: int = 42) -> pd.DataFrame:
    """
    Generate realistic synthetic OHLCV data for demo/offline mode.
    Uses geometric Brownian motion (GBM) — the standard financial model.
    """
    np.random.seed(seed)
    dates = pd.date_range(end=datetime.today(), periods=days, freq="B")

    # GBM parameters
    mu = 0.0003       # daily drift
    sigma = 0.015     # daily volatility
    S0 = 150.0        # starting price

    returns = np.random.normal(mu, sigma, days)
    prices = S0 * np.exp(np.cumsum(returns))

    # Build OHLC
    high = prices * (1 + np.abs(np.random.normal(0, 0.005, days)))
    low = prices * (1 - np.abs(np.random.normal(0, 0.005, days)))
    opens = np.roll(prices, 1)
    opens[0] = S0

    volume_base = 5_000_000
    volume = (volume_base * np.random.lognormal(0, 0.5, days)).astype(int)

    df = pd.DataFrame({
        "Open": opens,
        "High": high,
        "Low": low,
        "Close": prices,
        "Volume": volume,
    }, index=dates)

    return df


POPULAR_TICKERS = {
    "🍎 Apple (AAPL)": "AAPL",
    "🔍 Google (GOOGL)": "GOOGL",
    "🧠 NVIDIA (NVDA)": "NVDA",
    "⚡ Tesla (TSLA)": "TSLA",
    "📦 Amazon (AMZN)": "AMZN",
    "💻 Microsoft (MSFT)": "MSFT",
    "🏦 JPMorgan (JPM)": "JPM",
    "🛢 ExxonMobil (XOM)": "XOM",
}
