"""
Position manager — state machine for basket lifecycle and P&L tracking.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from config import COMBOS, RISK, SIZING
from data.market_data import MarketDataFetcher
from storage.database import TradeDatabase


class PositionManager:
    """Open, monitor, and close basket positions."""

    def __init__(self, db: TradeDatabase | None = None, mdf: MarketDataFetcher | None = None):
        self.db = db or TradeDatabase()
        self.mdf = mdf or MarketDataFetcher()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def has_open_position(self) -> bool:
        return self.db.get_open_position() is not None

    def get_open_position(self) -> dict | None:
        return self.db.get_open_position()

    # ------------------------------------------------------------------
    # Open basket
    # ------------------------------------------------------------------

    def open_basket(
        self,
        combo_id: int,
        entry_prices: dict[str, float],
        position_sizes: dict[str, dict],
        tp_usd: float,
        sl_usd: float,
        account_equity: float,
        signal_reason: str = "",
    ) -> int:
        """
        Record a new basket position.

        Parameters
        ----------
        combo_id : int
        entry_prices : {'EUR_USD': 1.085, 'GBP_USD': 1.065, 'USD_JPY': 150.5}
        position_sizes : output of RiskCalculator.position_sizes()
        tp_usd, sl_usd : dollar targets
        account_equity : current account size
        signal_reason : human-readable reason from signal engine

        Returns trade_id.
        """
        combo = COMBOS[combo_id]
        data = {
            "combo_id": combo_id,
            "combo_name": combo["name"],
            "tier": combo["tier"],
            "entry_timestamp": datetime.utcnow().isoformat(timespec="seconds"),
            "signal_reason": signal_reason,
            "eur_usd_direction": position_sizes["EUR_USD"]["direction"],
            "gbp_usd_direction": position_sizes["GBP_USD"]["direction"],
            "usd_jpy_direction": position_sizes["USD_JPY"]["direction"],
            "eur_usd_entry": entry_prices["EUR_USD"],
            "gbp_usd_entry": entry_prices["GBP_USD"],
            "usd_jpy_entry": entry_prices["USD_JPY"],
            "eur_usd_lots": position_sizes["EUR_USD"]["lots"],
            "gbp_usd_lots": position_sizes["GBP_USD"]["lots"],
            "usd_jpy_lots": position_sizes["USD_JPY"]["lots"],
            "tp_target_usd": tp_usd,
            "sl_target_usd": sl_usd,
            "account_equity": account_equity,
            "status": "open",
        }
        return self.db.insert_trade(data)

    # ------------------------------------------------------------------
    # P&L calculation
    # ------------------------------------------------------------------

    def update_pnl(self, current_prices: dict[str, float] | None = None) -> dict | None:
        """
        Calculate unrealised P&L for the open position.

        Returns None if no position, else a dict:
            unrealized_pnl_usd, pnl_pct, pair_pnls,
            time_open_days, should_close, close_reason
        """
        pos = self.get_open_position()
        if pos is None:
            return None

        if current_prices is None:
            prices = self.mdf.get_latest_prices()
            current_prices = {k: v["close"] for k, v in prices.items() if v["close"]}

        pair_pnls: dict[str, float] = {}
        for pair_key in ("EUR_USD", "GBP_USD", "USD_JPY"):
            entry = pos[f"{pair_key.lower()}_entry"]
            current = current_prices.get(pair_key)
            direction = pos[f"{pair_key.lower()}_direction"]
            lots = pos[f"{pair_key.lower()}_lots"]
            if entry is None or current is None:
                pair_pnls[pair_key] = 0.0
                continue
            pair_pnls[pair_key] = self._pair_pnl(pair_key, direction, entry, current, lots)

        total = sum(pair_pnls.values())

        # Time elapsed
        entry_dt = datetime.fromisoformat(pos["entry_timestamp"])
        elapsed = datetime.utcnow() - entry_dt
        time_open_days = elapsed.total_seconds() / 86400

        # Check exit triggers
        tp = pos["tp_target_usd"]
        sl = pos["sl_target_usd"]
        should_close = False
        close_reason = None

        if total >= tp:
            should_close = True
            close_reason = "TP hit"
        elif total <= -sl:
            should_close = True
            close_reason = "SL hit"
        elif time_open_days >= RISK["time_stop_days"]:
            should_close = True
            close_reason = "Time stop (5 days)"

        return {
            "trade_id": pos["id"],
            "unrealized_pnl_usd": round(total, 2),
            "pnl_pct": round(total / pos["account_equity"] * 100, 3) if pos["account_equity"] else 0.0,
            "pair_pnls": {k: round(v, 2) for k, v in pair_pnls.items()},
            "time_open_days": round(time_open_days, 2),
            "tp_target": tp,
            "sl_target": sl,
            "should_close": should_close,
            "close_reason": close_reason,
        }

    # ------------------------------------------------------------------
    # Close basket
    # ------------------------------------------------------------------

    def close_basket(self, close_reason: str, current_prices: dict[str, float] | None = None) -> dict | None:
        """Close the open position and record final P&L."""
        pos = self.get_open_position()
        if pos is None:
            return None

        if current_prices is None:
            prices = self.mdf.get_latest_prices()
            current_prices = {k: v["close"] for k, v in prices.items() if v["close"]}

        pair_pnls: dict[str, float] = {}
        for pair_key in ("EUR_USD", "GBP_USD", "USD_JPY"):
            entry = pos[f"{pair_key.lower()}_entry"]
            current = current_prices.get(pair_key)
            direction = pos[f"{pair_key.lower()}_direction"]
            lots = pos[f"{pair_key.lower()}_lots"]
            if entry is None or current is None:
                pair_pnls[pair_key] = 0.0
                continue
            pair_pnls[pair_key] = self._pair_pnl(pair_key, direction, entry, current, lots)

        total = sum(pair_pnls.values())

        exit_data = {
            "exit_timestamp": datetime.utcnow().isoformat(timespec="seconds"),
            "eur_usd_exit": current_prices.get("EUR_USD"),
            "gbp_usd_exit": current_prices.get("GBP_USD"),
            "usd_jpy_exit": current_prices.get("USD_JPY"),
            "eur_usd_pnl": round(pair_pnls["EUR_USD"], 2),
            "gbp_usd_pnl": round(pair_pnls["GBP_USD"], 2),
            "usd_jpy_pnl": round(pair_pnls["USD_JPY"], 2),
            "realized_pnl_usd": round(total, 2),
            "close_reason": close_reason,
            "status": "closed",
        }
        self.db.update_trade_exit(pos["id"], exit_data)
        return {"trade_id": pos["id"], **exit_data}

    # ------------------------------------------------------------------
    # P&L math
    # ------------------------------------------------------------------

    @staticmethod
    def _pair_pnl(pair_key: str, direction: int, entry: float, current: float, lots: float) -> float:
        """
        Calculate P&L in USD for a single leg.

        EUR/USD, GBP/USD (quote currency = USD):
            PnL = direction * (current - entry) * lots * 100,000

        USD/JPY (quote currency = JPY, convert to USD):
            PnL = direction * (current - entry) * lots * 100,000 / current
        """
        contract = SIZING["contract_size"]
        diff = current - entry
        if pair_key == "USD_JPY":
            # diff is in JPY pips (whole units); convert back to USD
            return direction * diff * lots * contract / current
        return direction * diff * lots * contract
