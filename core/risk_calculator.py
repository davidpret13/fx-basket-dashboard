"""
Risk calculator — position sizing and basket target computation.
"""

from __future__ import annotations

from config import COMBOS, RISK, SIZING
from data.market_data import MarketDataFetcher


class RiskCalculator:
    """Compute risk-normalised lot sizes and dollar TP/SL targets."""

    def __init__(self, account_equity: float):
        self.account_equity = account_equity
        self._mdf = MarketDataFetcher()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def basket_targets(self) -> dict:
        """Dollar TP and SL based on account equity."""
        return {
            "tp_usd": round(self.account_equity * RISK["tp_pct"], 2),
            "sl_usd": round(self.account_equity * RISK["sl_pct"], 2),
            "max_risk_usd": round(self.account_equity * RISK["max_basket_risk_pct"], 2),
        }

    def position_sizes(
        self,
        combo_id: int,
        base_lots: float,
        usd_jpy_price: float | None = None,
    ) -> dict[str, dict]:
        """
        Return risk-normalised lot sizes for each leg.

        Parameters
        ----------
        combo_id : int
            One of 1, 3, 4, 8.
        base_lots : float
            Lot size for EUR/USD and GBP/USD legs (e.g. 0.10).
        usd_jpy_price : float | None
            Current USD/JPY rate.  Used to scale the JPY leg.

        Returns
        -------
        dict keyed by pair_key with 'lots', 'direction', 'pip_value_usd'.
        """
        combo = COMBOS.get(combo_id)
        if combo is None:
            raise ValueError(f"Unknown combo_id: {combo_id}")

        rate = usd_jpy_price or SIZING["usd_jpy_base_rate"]
        jpy_multiplier = SIZING["usd_jpy_multiplier"] * (rate / SIZING["usd_jpy_base_rate"])
        jpy_lots = round(base_lots * jpy_multiplier, 2)

        sizes: dict[str, dict] = {}
        for pair_key, direction in combo["directions"].items():
            lots = jpy_lots if pair_key == "USD_JPY" else base_lots
            pv = self._mdf.pip_value_usd(pair_key, current_price=rate, lots=lots)
            sizes[pair_key] = {
                "lots": lots,
                "direction": direction,
                "pip_value_usd": round(pv, 4),
            }
        return sizes

    def validate_spread(
        self,
        combo_id: int,
        prices: dict,
        base_lots: float,
    ) -> dict:
        """
        Check that combined spread cost is < 20 % of the TP target.

        Returns dict with 'pass', 'spread_cost_usd', 'tp_usd', 'spread_pct'.
        """
        tp = self.basket_targets()["tp_usd"]
        sizes = self.position_sizes(combo_id, base_lots)

        total_spread_cost = 0.0
        for pair_key, info in sizes.items():
            spread_pips = self._mdf.get_spread_pips(pair_key, prices)
            pv = info["pip_value_usd"]
            total_spread_cost += spread_pips * pv

        spread_pct = total_spread_cost / tp if tp else 1.0
        return {
            "pass": spread_pct < RISK["max_spread_pct_of_tp"],
            "spread_cost_usd": round(total_spread_cost, 2),
            "tp_usd": tp,
            "spread_pct": round(spread_pct, 4),
        }
