"""
Market data fetcher — wraps yfinance for FX price retrieval.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
import yfinance as yf

from config import TICKERS, SIZING

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Cached data helpers (Streamlit TTL cache)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def _download_ohlc(ticker: str, period: str = "60d", interval: str = "1d") -> pd.DataFrame:
    """Download OHLC from yfinance with 15-min cache."""
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False)
        if df.empty:
            logger.warning("Empty data for %s", ticker)
            return pd.DataFrame()
        # Flatten multi-level columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df
    except Exception as exc:
        logger.error("Failed to download %s: %s", ticker, exc)
        return pd.DataFrame()


class MarketDataFetcher:
    """Fetch and cache FX market data via yfinance."""

    def get_historical_ohlc(self, pair_key: str, days: int = 60) -> pd.DataFrame:
        """
        Return a DataFrame with columns [Open, High, Low, Close, Volume]
        for the given pair key (e.g. 'EUR_USD').
        """
        ticker = TICKERS.get(pair_key)
        if ticker is None:
            raise ValueError(f"Unknown pair key: {pair_key}")
        period = f"{days}d"
        return _download_ohlc(ticker, period=period)

    def get_latest_prices(self) -> dict[str, dict]:
        """
        Return latest close/bid/ask for all trading pairs.

        Returns dict keyed by pair_key:
            {'EUR_USD': {'close': 1.085, 'bid': 1.0849, 'ask': 1.0851}, ...}
        """
        results: dict[str, dict] = {}
        for pair_key, ticker in TICKERS.items():
            df = _download_ohlc(ticker, period="5d")
            if df.empty:
                results[pair_key] = {"close": None, "bid": None, "ask": None}
                continue
            last_close = float(df["Close"].iloc[-1])
            # yfinance doesn't provide real-time bid/ask for FX;
            # approximate spread from High-Low of last bar
            last_high = float(df["High"].iloc[-1])
            last_low = float(df["Low"].iloc[-1])
            half_spread = (last_high - last_low) * 0.1  # rough estimate
            results[pair_key] = {
                "close": last_close,
                "bid": round(last_close - half_spread, 6),
                "ask": round(last_close + half_spread, 6),
            }
        return results

    def get_spread_pips(self, pair_key: str, prices: dict | None = None) -> float:
        """Estimate spread in pips for a pair."""
        if prices is None:
            prices = self.get_latest_prices()
        info = prices.get(pair_key, {})
        bid = info.get("bid")
        ask = info.get("ask")
        if bid is None or ask is None:
            return 3.0  # conservative default
        spread = ask - bid
        if pair_key == "USD_JPY":
            return spread * 100  # JPY pip = 0.01
        return spread * 10_000  # standard pip = 0.0001

    @staticmethod
    def pip_value_usd(pair_key: str, current_price: float | None = None, lots: float = 1.0) -> float:
        """
        Dollar value of 1 pip for *lots* standard lots.
        EUR/USD & GBP/USD: $10 per pip per standard lot (quote=USD).
        USD/JPY: (0.01 / rate) * contract_size * lots.
        """
        contract = SIZING["contract_size"]
        if pair_key in ("EUR_USD", "GBP_USD"):
            return 10.0 * lots
        if pair_key == "USD_JPY":
            rate = current_price or SIZING["usd_jpy_base_rate"]
            return (0.01 / rate) * contract * lots
        return 10.0 * lots  # fallback
