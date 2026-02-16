"""
Page 4 — Economic Calendar
Displays upcoming high-impact events for EUR, GBP, USD, JPY.
"""

from __future__ import annotations

import streamlit as st

from data.calendar_data import EconomicCalendar

# ------------------------------------------------------------------
st.header("Economic Calendar")
st.caption("High-impact events for EUR, GBP, USD, JPY that may block basket entries.")

cal = EconomicCalendar()

# ------------------------------------------------------------------
# Blocking check
# ------------------------------------------------------------------
is_blocked, blocking = cal.has_blocking_event(hours_ahead=24)

if is_blocked:
    st.error("TRADE BLOCKED — High-impact event within 24 hours:")
    for ev in blocking:
        st.markdown(f"- **{ev['currency']}** — {ev['event']} at {ev.get('datetime', 'TBD')}")
else:
    st.success("No blocking events detected in the next 24 hours (based on static schedule).")

st.info(
    "The calendar currently uses a static list of recurring events. "
    "For exact date/time filtering, integrate a live API (Finnhub, Investing.com) "
    "and update `data/calendar_data.py`."
)

# ------------------------------------------------------------------
# Event reference table
# ------------------------------------------------------------------
st.subheader("Recurring High-Impact Events")

events = cal.get_upcoming_events()

# Group by currency
for ccy in ["USD", "EUR", "GBP", "JPY"]:
    ccy_events = [e for e in events if e["currency"] == ccy]
    if ccy_events:
        st.markdown(f"### {ccy}")
        for ev in ccy_events:
            impact_icon = "[HIGH]" if ev["impact"] == "high" else "[MED]"
            st.markdown(
                f"- {impact_icon}  **{ev['event']}** — {ev.get('recurrence', '')}"
            )

st.divider()
st.caption(
    "Always verify exact event dates on TradingView or Forex Factory before trading. "
    "This page is a reference guide, not a real-time calendar."
)
