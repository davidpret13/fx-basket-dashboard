"""
SQLite persistence layer for the trade journal.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

from config import DB_PATH


_SCHEMA = """
CREATE TABLE IF NOT EXISTS trades (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    combo_id            INTEGER NOT NULL,
    combo_name          TEXT    NOT NULL,
    tier                INTEGER NOT NULL,

    entry_timestamp     TEXT    NOT NULL,
    signal_reason       TEXT,

    eur_usd_direction   INTEGER,
    gbp_usd_direction   INTEGER,
    usd_jpy_direction   INTEGER,

    eur_usd_entry       REAL,
    gbp_usd_entry       REAL,
    usd_jpy_entry       REAL,

    eur_usd_lots        REAL,
    gbp_usd_lots        REAL,
    usd_jpy_lots        REAL,

    tp_target_usd       REAL,
    sl_target_usd       REAL,
    account_equity      REAL,

    exit_timestamp      TEXT,
    eur_usd_exit        REAL,
    gbp_usd_exit        REAL,
    usd_jpy_exit        REAL,

    eur_usd_pnl         REAL,
    gbp_usd_pnl         REAL,
    usd_jpy_pnl         REAL,

    realized_pnl_usd    REAL,
    close_reason        TEXT,
    status              TEXT DEFAULT 'open',
    notes               TEXT DEFAULT ''
);
"""


class TradeDatabase:
    """Thin wrapper around SQLite for basket trade persistence."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._ensure_schema()

    # ------------------------------------------------------------------
    # Context helper
    # ------------------------------------------------------------------

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_schema(self):
        with self._conn() as conn:
            conn.executescript(_SCHEMA)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def insert_trade(self, data: dict) -> int:
        cols = [
            "combo_id", "combo_name", "tier", "entry_timestamp", "signal_reason",
            "eur_usd_direction", "gbp_usd_direction", "usd_jpy_direction",
            "eur_usd_entry", "gbp_usd_entry", "usd_jpy_entry",
            "eur_usd_lots", "gbp_usd_lots", "usd_jpy_lots",
            "tp_target_usd", "sl_target_usd", "account_equity", "status",
        ]
        placeholders = ", ".join("?" for _ in cols)
        col_names = ", ".join(cols)
        values = [data.get(c) for c in cols]
        with self._conn() as conn:
            cur = conn.execute(
                f"INSERT INTO trades ({col_names}) VALUES ({placeholders})", values
            )
            return cur.lastrowid  # type: ignore[return-value]

    def update_trade_exit(self, trade_id: int, exit_data: dict):
        sets = ", ".join(f"{k} = ?" for k in exit_data)
        vals = list(exit_data.values()) + [trade_id]
        with self._conn() as conn:
            conn.execute(f"UPDATE trades SET {sets} WHERE id = ?", vals)

    def get_open_position(self) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM trades WHERE status = 'open' ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None

    def get_trade_history(self, limit: int = 100) -> pd.DataFrame:
        with self._conn() as conn:
            df = pd.read_sql_query(
                f"SELECT * FROM trades ORDER BY id DESC LIMIT {limit}", conn
            )
        return df

    def get_performance_stats(self) -> dict:
        """Aggregate stats across closed trades."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT realized_pnl_usd FROM trades WHERE status = 'closed'"
            ).fetchall()

        if not rows:
            return {
                "total_trades": 0, "win_rate": 0.0,
                "avg_win": 0.0, "avg_loss": 0.0,
                "profit_factor": 0.0, "total_pnl": 0.0,
            }

        pnls = [r["realized_pnl_usd"] for r in rows if r["realized_pnl_usd"] is not None]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p <= 0]

        total_win = sum(wins)
        total_loss = abs(sum(losses)) if losses else 0.0

        return {
            "total_trades": len(pnls),
            "win_rate": round(len(wins) / len(pnls), 3) if pnls else 0.0,
            "avg_win": round(total_win / len(wins), 2) if wins else 0.0,
            "avg_loss": round(sum(losses) / len(losses), 2) if losses else 0.0,
            "profit_factor": round(total_win / total_loss, 2) if total_loss else float("inf"),
            "total_pnl": round(sum(pnls), 2),
        }
