"""
Data models for the trade journal and position tracking.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PositionLeg(BaseModel):
    pair_key: str                        # e.g. "EUR_USD"
    direction: Literal[1, -1]
    entry_price: float
    lots: float
    pip_value_usd: float = 0.0

    # filled on close
    exit_price: float | None = None
    realized_pnl: float | None = None


class BasketPosition(BaseModel):
    combo_id: int
    combo_name: str
    tier: int
    entry_timestamp: datetime = Field(default_factory=datetime.utcnow)
    signal_reason: str = ""
    legs: list[PositionLeg]
    tp_target_usd: float
    sl_target_usd: float
    account_equity: float
    base_lots: float
    status: Literal["open", "closed"] = "open"

    # filled on close
    exit_timestamp: datetime | None = None
    realized_pnl_usd: float | None = None
    close_reason: str | None = None


class TradeRecord(BaseModel):
    """Flat representation for database storage / display."""
    id: int | None = None
    combo_id: int
    combo_name: str
    tier: int
    entry_timestamp: str
    signal_reason: str

    eur_usd_direction: int
    gbp_usd_direction: int
    usd_jpy_direction: int

    eur_usd_entry: float
    gbp_usd_entry: float
    usd_jpy_entry: float

    eur_usd_lots: float
    gbp_usd_lots: float
    usd_jpy_lots: float

    tp_target_usd: float
    sl_target_usd: float
    account_equity: float

    # Exit
    exit_timestamp: str | None = None
    eur_usd_exit: float | None = None
    gbp_usd_exit: float | None = None
    usd_jpy_exit: float | None = None

    eur_usd_pnl: float | None = None
    gbp_usd_pnl: float | None = None
    usd_jpy_pnl: float | None = None

    realized_pnl_usd: float | None = None
    close_reason: str | None = None
    status: str = "open"
    notes: str = ""
