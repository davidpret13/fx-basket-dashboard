"""
Signal engine — decision tree that maps indicator states to basket combos.
"""

from __future__ import annotations

from config import COMBOS, SIGNAL
from core.indicators import TrendDetector
from data.market_data import MarketDataFetcher


class SignalEngine:
    """Evaluate the triangular basket decision tree and entry checklist."""

    def __init__(
        self,
        market_data: MarketDataFetcher | None = None,
        trend_detector: TrendDetector | None = None,
    ):
        self.mdf = market_data or MarketDataFetcher()
        self.td = trend_detector or TrendDetector()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate(self, has_open_position: bool = False) -> dict:
        """
        Run the full decision tree.

        Returns
        -------
        dict
            signal       : 'combo_1' | 'combo_3' | 'combo_4' | 'combo_8' | 'no_trade'
            combo_id     : int | None
            combo        : dict | None        (from config.COMBOS)
            reason       : str
            confidence   : float              0.0 – 1.0
            indicators   : dict               individual indicator results
            checklist    : dict               bool per check
        """
        # 1. Fetch indicator data
        eur_gbp_ohlc = self.mdf.get_historical_ohlc("EUR_GBP", days=30)
        usd_jpy_ohlc = self.mdf.get_historical_ohlc("USD_JPY", days=30)
        dxy_ohlc = self.mdf.get_historical_ohlc("DXY", days=30)

        eur_gbp = self.td.calculate_trend(eur_gbp_ohlc)
        usd_jpy = self.td.calculate_trend(usd_jpy_ohlc)
        dxy = self.td.calculate_trend(dxy_ohlc, is_dxy=True)

        indicators = {
            "EUR_GBP": eur_gbp,
            "USD_JPY": usd_jpy,
            "DXY": dxy,
        }

        # 2. Map to combo
        combo_id, reason = self._map_to_combo(
            eur_gbp["state"], usd_jpy["state"], dxy["state"]
        )

        # 3. Alignment count
        non_flat = sum(
            1 for v in [eur_gbp["state"], usd_jpy["state"], dxy["state"]]
            if v not in ("flat",)
        )
        aligned = non_flat >= SIGNAL["min_aligned_indicators"]

        # 4. Build checklist
        checklist = {
            "indicator_alignment": aligned,
            "no_event_within_24h": True,       # placeholder — calendar page fills this
            "spread_acceptable": True,         # placeholder — risk calc fills this
            "no_existing_position": not has_open_position,
        }
        all_pass = all(checklist.values()) and combo_id is not None

        # 5. Confidence score
        confidence = self._confidence(non_flat, checklist, combo_id)

        # 6. Assemble result
        if combo_id and all_pass:
            signal = f"combo_{combo_id}"
        else:
            signal = "no_trade"

        return {
            "signal": signal,
            "combo_id": combo_id,
            "combo": COMBOS.get(combo_id) if combo_id else None,
            "reason": reason,
            "confidence": confidence,
            "indicators": indicators,
            "checklist": checklist,
        }

    # ------------------------------------------------------------------
    # Decision tree
    # ------------------------------------------------------------------

    @staticmethod
    def _map_to_combo(eur_gbp: str, usd_jpy: str, dxy: str) -> tuple[int | None, str]:
        """Core rule engine."""

        # Tier 1 — DXY must be flat
        if dxy == "flat":
            if eur_gbp == "rising" and usd_jpy == "rising":
                return 3, "EUR/GBP rising + USD/JPY rising + DXY flat  ->  Combo 3 (Tier 1)"
            if eur_gbp == "falling" and usd_jpy == "rising":
                return 4, "EUR/GBP falling + USD/JPY rising + DXY flat  ->  Combo 4 (Tier 1)"

        # Tier 2
        if eur_gbp == "flat" and usd_jpy == "rising" and dxy == "weak":
            return 1, "USD/JPY rising + DXY weak + EUR/GBP flat  ->  Combo 1 (Tier 2 Risk-On)"
        if eur_gbp == "flat" and usd_jpy == "falling" and dxy == "strong":
            return 8, "USD/JPY falling + DXY strong + EUR/GBP flat  ->  Combo 8 (Tier 2 Risk-Off)"

        # No clear match
        parts = []
        if eur_gbp == "flat" and usd_jpy in ("flat",) and dxy == "flat":
            return None, "All indicators flat — no directional bias"
        parts = [f"EUR/GBP {eur_gbp}", f"USD/JPY {usd_jpy}", f"DXY {dxy}"]
        return None, "No clear pattern match: " + ", ".join(parts)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _confidence(non_flat: int, checklist: dict, combo_id: int | None) -> float:
        if combo_id is None:
            return 0.0
        base = 0.70 if non_flat == 2 else 0.90 if non_flat >= 3 else 0.50
        failed = sum(1 for v in checklist.values() if not v)
        return max(0.0, round(base - failed * 0.20, 2))
