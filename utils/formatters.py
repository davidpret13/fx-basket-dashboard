"""
Display formatting utilities for the Streamlit UI.
"""

from __future__ import annotations


def fmt_dollar(value: float | None) -> str:
    if value is None:
        return "—"
    sign = "+" if value > 0 else ""
    return f"{sign}${value:,.2f}"


def fmt_pct(value: float | None, decimals: int = 2) -> str:
    if value is None:
        return "—"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def fmt_lots(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.2f}"


def fmt_price(value: float | None, pair_key: str = "") -> str:
    if value is None:
        return "—"
    if "JPY" in pair_key:
        return f"{value:.3f}"
    return f"{value:.5f}"


def direction_label(d: int) -> str:
    return "LONG" if d == 1 else "SHORT"


def direction_arrow(d: int) -> str:
    return "^" if d == 1 else "v"


def trend_icon(state: str) -> str:
    icons = {
        "rising": "^ Rising",
        "falling": "v Falling",
        "flat": "- Flat",
        "strong": "^ Strong",
        "weak": "v Weak",
    }
    return icons.get(state, state)


def tier_badge(tier: int) -> str:
    if tier == 1:
        return "TIER 1 (Best Hedged)"
    return "TIER 2 (Partial Hedge)"


def confidence_bar(conf: float) -> str:
    filled = int(conf * 10)
    return "#" * filled + "." * (10 - filled) + f"  {conf*100:.0f}%"
