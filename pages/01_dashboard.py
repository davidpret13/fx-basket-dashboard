"""
Page 1 — Signal Dashboard
Shows live indicator states, combo recommendation, and entry checklist.
"""

from __future__ import annotations

import streamlit as st

from config import COMBOS, PAIR_LABELS, RISK
from core.indicators import TrendDetector
from core.signal_engine import SignalEngine
from core.risk_calculator import RiskCalculator
from core.position_manager import PositionManager
from data.market_data import MarketDataFetcher
from storage.database import TradeDatabase
from utils.formatters import (
    direction_label, fmt_dollar, fmt_lots, fmt_pct, fmt_price,
    tier_badge, trend_icon,
)

# ------------------------------------------------------------------
# Page config
# ------------------------------------------------------------------
st.header("Signal Dashboard")

# Shared state
account_equity = st.session_state.get("account_equity", 10_000)
base_lots = st.session_state.get("base_lots", 0.10)

# Instantiate services
mdf = MarketDataFetcher()
db = TradeDatabase()
pm = PositionManager(db=db, mdf=mdf)
se = SignalEngine(market_data=mdf)
rc = RiskCalculator(account_equity)

# ------------------------------------------------------------------
# Evaluate signal
# ------------------------------------------------------------------
with st.spinner("Fetching market data and evaluating signal..."):
    result = se.evaluate(has_open_position=pm.has_open_position())

indicators = result["indicators"]
checklist = result["checklist"]
combo = result["combo"]
combo_id = result["combo_id"]

# ------------------------------------------------------------------
# Signal banner
# ------------------------------------------------------------------
if result["signal"] != "no_trade" and combo:
    st.success(
        f"**Signal: COMBO {combo_id}** — {combo['name']}  |  "
        f"{tier_badge(combo['tier'])}  |  Confidence: {result['confidence']*100:.0f}%"
    )
else:
    st.info(f"**No Trade Signal**  —  {result['reason']}")

st.caption(result["reason"])

# ------------------------------------------------------------------
# Indicator cards
# ------------------------------------------------------------------
st.subheader("Indicator States")
col1, col2, col3 = st.columns(3)

for col, (key, label) in zip(
    [col1, col2, col3],
    [("EUR_GBP", "EUR/GBP"), ("USD_JPY", "USD/JPY"), ("DXY", "DXY")]
):
    ind = indicators[key]
    with col:
        st.metric(
            label=label,
            value=fmt_price(ind["close"], key),
            delta=fmt_pct(ind["roc"] * 100 if ind["roc"] else 0, 2) + " (5d ROC)",
        )
        st.caption(f"Trend: **{trend_icon(ind['state'])}**")

# ------------------------------------------------------------------
# Entry checklist
# ------------------------------------------------------------------
st.subheader("Entry Checklist")
checks = [
    ("Indicator Alignment (2+ of 3 non-flat)", checklist["indicator_alignment"]),
    ("No Major Event within 24h", checklist["no_event_within_24h"]),
    ("Spread Cost < 20% of TP", checklist["spread_acceptable"]),
    ("No Existing Position Open", checklist["no_existing_position"]),
]

all_pass = True
for label, passed in checks:
    icon = "  [PASS]" if passed else "  [FAIL]"
    if passed:
        st.markdown(f"- {icon}  {label}")
    else:
        st.markdown(f"- {icon}  {label}")
        all_pass = False

# ------------------------------------------------------------------
# Position sizing detail (if signal active)
# ------------------------------------------------------------------
if combo_id and combo:
    st.subheader("Basket Details")

    prices = mdf.get_latest_prices()
    usd_jpy_close = prices.get("USD_JPY", {}).get("close")
    sizes = rc.position_sizes(combo_id, base_lots, usd_jpy_close)
    targets = rc.basket_targets()

    # Spread validation
    spread_info = rc.validate_spread(combo_id, prices, base_lots)
    checklist["spread_acceptable"] = spread_info["pass"]

    c1, c2, c3 = st.columns(3)
    for c, pair_key in zip([c1, c2, c3], ["EUR_USD", "GBP_USD", "USD_JPY"]):
        s = sizes[pair_key]
        p = prices.get(pair_key, {}).get("close")
        with c:
            st.markdown(
                f"**{PAIR_LABELS[pair_key]}**: {direction_label(s['direction'])} "
                f"{fmt_lots(s['lots'])} lots @ {fmt_price(p, pair_key)}"
            )
            st.caption(f"Pip value: {fmt_dollar(s['pip_value_usd'])}/pip")

    st.markdown(
        f"**TP Target:** {fmt_dollar(targets['tp_usd'])}  |  "
        f"**SL:** {fmt_dollar(-targets['sl_usd'])}  |  "
        f"**Spread cost:** {fmt_dollar(spread_info['spread_cost_usd'])} "
        f"({fmt_pct(spread_info['spread_pct']*100)})"
    )

    # ------------------------------------------------------------------
    # Execute button
    # ------------------------------------------------------------------
    if all_pass and not pm.has_open_position():
        st.divider()
        if st.button("Record Basket Trade", type="primary", use_container_width=True):
            entry_prices = {
                "EUR_USD": prices["EUR_USD"]["close"],
                "GBP_USD": prices["GBP_USD"]["close"],
                "USD_JPY": prices["USD_JPY"]["close"],
            }
            trade_id = pm.open_basket(
                combo_id=combo_id,
                entry_prices=entry_prices,
                position_sizes=sizes,
                tp_usd=targets["tp_usd"],
                sl_usd=targets["sl_usd"],
                account_equity=account_equity,
                signal_reason=result["reason"],
            )
            st.success(f"Basket trade #{trade_id} recorded! Switch to Position Monitor to track P&L.")
            st.rerun()
    elif pm.has_open_position():
        st.warning("Cannot open — a basket position is already active. Close it first.")
