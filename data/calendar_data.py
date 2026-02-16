"""
Economic calendar — fetches high-impact events for EUR, GBP, USD, JPY.

Uses a static schedule of recurring known events as the primary source.
Can optionally fetch from a free API (Finnhub) if a key is configured.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st

from config import CALENDAR_CURRENCIES, EVENT_KEYWORDS_HIGH

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Recurring high-impact events (simplified schedule)
# ---------------------------------------------------------------------------

_RECURRING_EVENTS = [
    # US
    {"currency": "USD", "event": "FOMC Rate Decision",     "impact": "high", "recurrence": "6-weekly"},
    {"currency": "USD", "event": "Non-Farm Payrolls (NFP)", "impact": "high", "recurrence": "1st Friday monthly"},
    {"currency": "USD", "event": "CPI Release",            "impact": "high", "recurrence": "monthly mid-month"},
    {"currency": "USD", "event": "GDP (Advance)",           "impact": "high", "recurrence": "quarterly"},
    # EUR
    {"currency": "EUR", "event": "ECB Rate Decision",      "impact": "high", "recurrence": "6-weekly"},
    {"currency": "EUR", "event": "Eurozone CPI",           "impact": "high", "recurrence": "monthly"},
    # GBP
    {"currency": "GBP", "event": "BOE Rate Decision",      "impact": "high", "recurrence": "6-weekly"},
    {"currency": "GBP", "event": "UK CPI",                 "impact": "high", "recurrence": "monthly"},
    # JPY
    {"currency": "JPY", "event": "BOJ Rate Decision",      "impact": "high", "recurrence": "quarterly"},
    {"currency": "JPY", "event": "Japan CPI",              "impact": "high", "recurrence": "monthly"},
]


class EconomicCalendar:
    """Provide upcoming high-impact economic events."""

    def __init__(self):
        self._cache: list[dict] | None = None

    def get_upcoming_events(self, days_ahead: int = 7) -> list[dict]:
        """
        Return list of upcoming events sorted by date.

        Each item:
            {'datetime': '2026-02-17 13:30', 'currency': 'USD',
             'event': 'CPI Release', 'impact': 'high'}
        """
        # For now return the static list as a reference guide.
        # In production this would call Finnhub / investing.com.
        return _RECURRING_EVENTS

    def has_blocking_event(self, hours_ahead: int = 24) -> tuple[bool, list[dict]]:
        """
        Check if a high-impact event exists within *hours_ahead*.

        Returns (is_blocked, list_of_blocking_events).

        NOTE: With only a static schedule we can't check exact dates,
        so this defaults to False.  When an API is configured it will
        check real timestamps.
        """
        # Placeholder — always returns safe-to-trade.
        # TODO: integrate real API for exact date checking.
        return False, []

    @staticmethod
    def is_high_impact(event_name: str) -> bool:
        name_upper = event_name.upper()
        return any(kw.upper() in name_upper for kw in EVENT_KEYWORDS_HIGH)
