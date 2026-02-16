"""
Page 3 — Trade Journal & Analytics
Historical trade log with performance metrics and charts.
"""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from storage.database import TradeDatabase
from utils.formatters import fmt_dollar, fmt_pct

# ------------------------------------------------------------------
st.header("Trade Journal & Analytics")

db = TradeDatabase()

# ------------------------------------------------------------------
# Performance summary
# ------------------------------------------------------------------
stats = db.get_performance_stats()

if stats["total_trades"] == 0:
    st.info("No closed trades yet. Complete a full basket cycle to see analytics here.")
else:
    st.subheader("Performance Summary")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Trades", stats["total_trades"])
    c2.metric("Win Rate", fmt_pct(stats["win_rate"] * 100))
    c3.metric("Profit Factor", f"{stats['profit_factor']:.2f}")
    c4.metric("Total P&L", fmt_dollar(stats["total_pnl"]))

    c5, c6 = st.columns(2)
    c5.metric("Avg Win", fmt_dollar(stats["avg_win"]))
    c6.metric("Avg Loss", fmt_dollar(stats["avg_loss"]))

# ------------------------------------------------------------------
# Trade history table
# ------------------------------------------------------------------
st.subheader("Trade History")
df = db.get_trade_history(limit=200)

if df.empty:
    st.info("No trades recorded yet.")
    st.stop()

# Display columns
display_cols = [
    "id", "combo_id", "combo_name", "tier", "entry_timestamp",
    "eur_usd_entry", "gbp_usd_entry", "usd_jpy_entry",
    "eur_usd_lots", "gbp_usd_lots", "usd_jpy_lots",
    "tp_target_usd", "sl_target_usd",
    "exit_timestamp", "realized_pnl_usd", "close_reason", "status",
]
show_cols = [c for c in display_cols if c in df.columns]
st.dataframe(df[show_cols], use_container_width=True, hide_index=True)

# CSV export
csv = df.to_csv(index=False)
st.download_button("Export to CSV", csv, "basket_trades.csv", "text/csv")

# ------------------------------------------------------------------
# Charts (closed trades only)
# ------------------------------------------------------------------
closed = df[df["status"] == "closed"].copy()
if closed.empty:
    st.stop()

st.subheader("Equity Curve")
closed = closed.sort_values("id")
closed["cumulative_pnl"] = closed["realized_pnl_usd"].cumsum()

fig_eq = go.Figure()
fig_eq.add_trace(go.Scatter(
    x=closed["exit_timestamp"],
    y=closed["cumulative_pnl"],
    mode="lines+markers",
    line=dict(width=2),
    name="Cumulative P&L",
))
fig_eq.update_layout(
    xaxis_title="Date", yaxis_title="Cumulative P&L ($)",
    height=350, margin=dict(t=20, b=40),
)
st.plotly_chart(fig_eq, use_container_width=True)

# Win rate by combo
st.subheader("Win Rate by Combo")
closed["is_win"] = closed["realized_pnl_usd"] > 0
combo_stats = closed.groupby("combo_name").agg(
    trades=("id", "count"),
    wins=("is_win", "sum"),
    avg_pnl=("realized_pnl_usd", "mean"),
).reset_index()
combo_stats["win_rate"] = combo_stats["wins"] / combo_stats["trades"] * 100

fig_wr = px.bar(
    combo_stats, x="combo_name", y="win_rate",
    text="trades", labels={"combo_name": "Combo", "win_rate": "Win Rate (%)"},
    height=300,
)
fig_wr.update_layout(margin=dict(t=20, b=40))
st.plotly_chart(fig_wr, use_container_width=True)

# P&L distribution
st.subheader("P&L Distribution")
fig_dist = px.histogram(
    closed, x="realized_pnl_usd", nbins=20,
    labels={"realized_pnl_usd": "Realized P&L ($)"},
    height=300,
)
fig_dist.update_layout(margin=dict(t=20, b=40))
st.plotly_chart(fig_dist, use_container_width=True)
