"""
FX Triangular Basket Strategy — Configuration
All thresholds, combo definitions, and constants live here.
"""

# ---------------------------------------------------------------------------
# Instrument tickers (Yahoo Finance symbols)
# ---------------------------------------------------------------------------
TICKERS = {
    "EUR_USD": "EURUSD=X",
    "GBP_USD": "GBPUSD=X",
    "USD_JPY": "USDJPY=X",
    "EUR_GBP": "EURGBP=X",
    "DXY": "DX-Y.NYB",
}

PAIR_LABELS = {
    "EUR_USD": "EUR/USD",
    "GBP_USD": "GBP/USD",
    "USD_JPY": "USD/JPY",
    "EUR_GBP": "EUR/GBP",
    "DXY": "DXY",
}

# ---------------------------------------------------------------------------
# Combo definitions
# direction: +1 = long, -1 = short for each pair
# ---------------------------------------------------------------------------
COMBOS = {
    1: {
        "directions": {"EUR_USD": 1, "GBP_USD": 1, "USD_JPY": 1},
        "tier": 2,
        "name": "Risk-On Basket",
        "net_exposure": "Long EUR & GBP, Short JPY. Small net long USD.",
        "use_when": "EUR/GBP flat, USD/JPY rising, DXY weak",
    },
    3: {
        "directions": {"EUR_USD": 1, "GBP_USD": -1, "USD_JPY": 1},
        "tier": 1,
        "name": "Long EUR vs GBP & JPY",
        "net_exposure": "Long EUR. Short GBP & JPY. USD ~flat.",
        "use_when": "EUR/GBP rising, USD/JPY rising, DXY flat",
    },
    4: {
        "directions": {"EUR_USD": -1, "GBP_USD": 1, "USD_JPY": 1},
        "tier": 1,
        "name": "Long GBP vs EUR & JPY",
        "net_exposure": "Long GBP. Short EUR & JPY. USD ~flat.",
        "use_when": "EUR/GBP falling, USD/JPY rising, DXY flat",
    },
    8: {
        "directions": {"EUR_USD": -1, "GBP_USD": -1, "USD_JPY": 1},
        "tier": 2,
        "name": "Risk-Off Basket",
        "net_exposure": "Short EUR & GBP. Long JPY. Full USD offset.",
        "use_when": "EUR/GBP flat, USD/JPY falling, DXY strong",
    },
}

# ---------------------------------------------------------------------------
# Signal thresholds
# ---------------------------------------------------------------------------
SIGNAL = {
    "roc_lookback_days": 5,           # Rate-of-change window
    "trend_threshold": 0.003,         # ±0.3 % for rising / falling
    "dxy_flat_band": 0.002,           # ±0.2 % — tighter for the index
    "min_aligned_indicators": 2,      # At least 2 of 3 must be non-flat
}

# ---------------------------------------------------------------------------
# Risk / money-management parameters
# ---------------------------------------------------------------------------
RISK = {
    "max_basket_risk_pct": 0.015,     # 1.5 % max risk per basket
    "tp_pct": 0.0075,                 # 0.75 % take-profit target
    "sl_pct": 0.015,                  # 1.5 % stop-loss
    "max_spread_pct_of_tp": 0.20,     # Spread must be < 20 % of TP
    "time_stop_days": 5,              # Close after 5 trading days
}

# ---------------------------------------------------------------------------
# Position-sizing helpers
# ---------------------------------------------------------------------------
SIZING = {
    "contract_size": 100_000,         # 1 standard lot
    "eur_usd_pip_value": 10.0,        # $ per pip per standard lot
    "gbp_usd_pip_value": 10.0,
    "usd_jpy_base_rate": 150.0,       # Reference rate for multiplier
    "usd_jpy_multiplier": 1.5,        # Lot multiplier at base rate
}

# ---------------------------------------------------------------------------
# ATR volatility filter (optional enhancement)
# ---------------------------------------------------------------------------
ATR = {
    "period": 14,
    "high_vol_pct": 1.2,             # ATR% above this → high volatility
    "low_vol_pct": 0.4,              # ATR% below this → low volatility
}

# ---------------------------------------------------------------------------
# Economic calendar — high-impact event keywords
# ---------------------------------------------------------------------------
CALENDAR_CURRENCIES = ["USD", "EUR", "GBP", "JPY"]
EVENT_KEYWORDS_HIGH = [
    "Interest Rate",
    "Fed Funds Rate",
    "ECB Rate",
    "BOE Rate",
    "BOJ Rate",
    "FOMC",
    "NFP",
    "Non-Farm",
    "CPI",
    "GDP",
]

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
import os as _os
_PROJECT_DIR = _os.path.dirname(_os.path.abspath(__file__))
DB_PATH = _os.path.join(_PROJECT_DIR, "trades.db")
