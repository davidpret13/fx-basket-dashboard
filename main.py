"""
FX Triangular Basket Strategy Dashboard
========================================
Entry point for Streamlit.

Run with:
    streamlit run main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Ensure the project root is on sys.path so local imports work.
_ROOT = str(Path(__file__).resolve().parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# ------------------------------------------------------------------
# Page configuration (must be the first Streamlit call)
# ------------------------------------------------------------------
st.set_page_config(
    page_title="FX Basket Strategy",
    page_icon="$",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Multi-page navigation
# ------------------------------------------------------------------
pages = {
    "Trading": [
        st.Page("pages/01_dashboard.py",        title="Signal Dashboard",    icon=":material/monitoring:"),
        st.Page("pages/02_position_tracker.py",  title="Position Monitor",   icon=":material/trending_up:"),
    ],
    "Analysis": [
        st.Page("pages/03_trade_journal.py",     title="Trade Journal",      icon=":material/menu_book:"),
        st.Page("pages/04_calendar.py",          title="Economic Calendar",  icon=":material/calendar_month:"),
    ],
}

pg = st.navigation(pages)

# ------------------------------------------------------------------
# Sidebar — global settings
# ------------------------------------------------------------------
with st.sidebar:
    st.title("FX Basket Strategy")
    st.divider()

    st.subheader("Account Settings")
    account_equity = st.number_input(
        "Account Equity ($)",
        min_value=100,
        max_value=10_000_000,
        value=st.session_state.get("account_equity", 10_000),
        step=500,
        help="Your total account size in USD. Used for TP/SL targets and position sizing.",
    )
    st.session_state["account_equity"] = account_equity

    base_lots = st.number_input(
        "Base Lot Size",
        min_value=0.01,
        max_value=10.0,
        value=st.session_state.get("base_lots", 0.10),
        step=0.01,
        format="%.2f",
        help="Lot size for EUR/USD & GBP/USD legs. USD/JPY is auto-scaled (~1.5x).",
    )
    st.session_state["base_lots"] = base_lots

    st.divider()

    st.subheader("Quick Reference")
    st.markdown(
        """
        **Tier 1 Combos** (best hedged):
        - C3: Long EUR, Short GBP & JPY
        - C4: Long GBP, Short EUR & JPY

        **Tier 2 Combos** (partial hedge):
        - C1: Risk-On (Long EUR & GBP, Short JPY)
        - C8: Risk-Off (Short EUR & GBP, Long JPY)

        **Targets**: TP 0.75% / SL 1.5% / Time 5 days
        """
    )

    st.divider()
    st.caption("FX Basket Strategy Dashboard v1.0")
    st.caption("For research & paper trading only.")

# ------------------------------------------------------------------
# Run selected page
# ------------------------------------------------------------------
pg.run()
