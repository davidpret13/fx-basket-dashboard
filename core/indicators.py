"""
Trend detection — rate-of-change and ATR-based classification.
"""

from __future__ import annotations

import pandas as pd

from config import SIGNAL, ATR


class TrendDetector:
    """Classify price series as rising / falling / flat using 5-day ROC."""

    def __init__(
        self,
        roc_lookback: int = SIGNAL["roc_lookback_days"],
        trend_threshold: float = SIGNAL["trend_threshold"],
        dxy_flat_band: float = SIGNAL["dxy_flat_band"],
    ):
        self.roc_lookback = roc_lookback
        self.trend_threshold = trend_threshold
        self.dxy_flat_band = dxy_flat_band

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def calculate_trend(self, ohlc: pd.DataFrame, is_dxy: bool = False) -> dict:
        """
        Return trend state and supporting data.

        Returns:
            {
                'state': 'rising' | 'falling' | 'flat',
                'roc': 0.0042,          # raw rate-of-change
                'close': 0.8670,        # latest close
                'close_n': 0.8634,      # close N days ago
            }
        """
        if ohlc.empty or len(ohlc) < self.roc_lookback + 1:
            return {"state": "flat", "roc": 0.0, "close": None, "close_n": None}

        close_now = float(ohlc["Close"].iloc[-1])
        close_prev = float(ohlc["Close"].iloc[-(self.roc_lookback + 1)])
        roc = (close_now - close_prev) / close_prev

        threshold = self.dxy_flat_band if is_dxy else self.trend_threshold

        if roc > threshold:
            state = "rising" if not is_dxy else "strong"
        elif roc < -threshold:
            state = "falling" if not is_dxy else "weak"
        else:
            state = "flat"

        return {
            "state": state,
            "roc": round(roc, 6),
            "close": round(close_now, 5),
            "close_n": round(close_prev, 5),
        }

    def calculate_atr_regime(self, ohlc: pd.DataFrame, period: int = ATR["period"]) -> dict:
        """
        ATR-based volatility regime classification.

        Returns:
            {
                'atr': 0.0085,
                'atr_pct': 0.78,
                'regime': 'normal' | 'high_volatility' | 'low_volatility',
            }
        """
        if ohlc.empty or len(ohlc) < period + 1:
            return {"atr": 0.0, "atr_pct": 0.0, "regime": "normal"}

        high = ohlc["High"].astype(float)
        low = ohlc["Low"].astype(float)
        close = ohlc["Close"].astype(float)

        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean().iloc[-1]

        last_close = float(close.iloc[-1])
        atr_pct = (atr / last_close) * 100 if last_close else 0.0

        if atr_pct > ATR["high_vol_pct"]:
            regime = "high_volatility"
        elif atr_pct < ATR["low_vol_pct"]:
            regime = "low_volatility"
        else:
            regime = "normal"

        return {
            "atr": round(float(atr), 6),
            "atr_pct": round(atr_pct, 3),
            "regime": regime,
        }
