"""
Page 2 — Position Tracker
Monitors the open basket position's combined P&L in real time.
"""

from __future__ import annotations

import streamlit as st

from config import PAIR_LABELS, RISK
from core.position_manager import PositionManager
from data.market_data import MarketDataFetcher
from storage.database import TradeDatabase
from utils.formatters import direction_label, fmt_dollar, fmt_lots, fmt_pct, fmt_price

# ------------------------------------------------------------------
st.header("Position Monitor")

db = TradeDatabase()
mdf = MarketDataFetcher()
pm = PositionManager(db=db, mdf=mdf)

pos = pm.get_open_position()

if pos is None:
    st.info("No open basket position. Go to the Signal Dashboard to open one.")
    st.stop()

# ------------------------------------------------------------------
# Position header
# ------------------------------------------------------------------
st.subheader(f"Position #{pos['id']} — Combo {pos['combo_id']} ({pos['combo_name']})")
st.caption(
    f"Opened: {pos['entry_timestamp']}  |  "
    f"Tier {pos['tier']}  |  Reason: {pos['signal_reason']}"
)

# ------------------------------------------------------------------
# P&L calculation
# ------------------------------------------------------------------
with st.spinner("Calculating P&L..."):
    pnl = pm.update_pnl()

if pnl is None:
    st.error("Could not calculate P&L — market data unavailable.")
    st.stop()

# ------------------------------------------------------------------
# Combined P&L display
# ------------------------------------------------------------------
col_pnl, col_time = st.columns(2)

with col_pnl:
    pnl_color = "normal" if pnl["unrealized_pnl_usd"] >= 0 else "inverse"
    st.metric(
        "Combined P&L",
        fmt_dollar(pnl["unrealized_pnl_usd"]),
        delta=fmt_pct(pnl["pnl_pct"]) + " of account",
    )

with col_time:
    days_left = max(0, RISK["time_stop_days"] - pnl["time_open_days"])
    st.metric("Time Open", f"{pnl['time_open_days']:.1f} days", delta=f"{days_left:.1f} days remaining")

# ------------------------------------------------------------------
# Progress bars
# ------------------------------------------------------------------
st.subheader("Progress")

tp = pnl["tp_target"]
sl = pnl["sl_target"]
current = pnl["unrealized_pnl_usd"]

# TP progress (0-100%)
tp_pct = max(0.0, min(1.0, current / tp)) if tp else 0.0
st.markdown(f"**To TP ({fmt_dollar(tp)}):**")
st.progress(tp_pct, text=f"{tp_pct*100:.1f}%")

# SL progress (0-100%, where 100% means SL hit)
sl_pct = max(0.0, min(1.0, abs(min(current, 0)) / sl)) if sl else 0.0
st.markdown(f"**To SL ({fmt_dollar(-sl)}):**")
st.progress(sl_pct, text=f"{sl_pct*100:.1f}%")

# Time stop progress
time_pct = min(1.0, pnl["time_open_days"] / RISK["time_stop_days"])
st.markdown(f"**Time stop ({RISK['time_stop_days']} days):**")
st.progress(time_pct, text=f"{time_pct*100:.1f}%")

# ------------------------------------------------------------------
# Pair-by-pair breakdown
# ------------------------------------------------------------------
st.subheader("Pair Breakdown")
c1, c2, c3 = st.columns(3)

prices = mdf.get_latest_prices()
for col, pair_key in zip([c1, c2, c3], ["EUR_USD", "GBP_USD", "USD_JPY"]):
    entry = pos[f"{pair_key.lower()}_entry"]
    direction = pos[f"{pair_key.lower()}_direction"]
    lots = pos[f"{pair_key.lower()}_lots"]
    current_price = prices.get(pair_key, {}).get("close")
    leg_pnl = pnl["pair_pnls"].get(pair_key, 0.0)

    with col:
        st.markdown(f"**{PAIR_LABELS[pair_key]}** — {direction_label(direction)} {fmt_lots(lots)} lots")
        st.markdown(
            f"Entry: {fmt_price(entry, pair_key)}  |  "
            f"Now: {fmt_price(current_price, pair_key)}"
        )
        st.metric("Leg P&L", fmt_dollar(leg_pnl))

# ------------------------------------------------------------------
# Exit triggers
# ------------------------------------------------------------------
if pnl["should_close"]:
    st.warning(f"EXIT SIGNAL: {pnl['close_reason']}  —  Consider closing the basket now.")

# ------------------------------------------------------------------
# Manual close
# ------------------------------------------------------------------
st.divider()
close_reason = st.selectbox("Close reason", ["Manual close", "TP hit", "SL hit", "Time stop", "Event stop"])
if st.button("Close Position", type="primary", use_container_width=True):
    result = pm.close_basket(close_reason=close_reason)
    if result:
        st.success(
            f"Position #{result['trade_id']} closed.  "
            f"Realised P&L: {fmt_dollar(result['realized_pnl_usd'])}"
        )
        st.rerun()
    else:
        st.error("Failed to close position.")
