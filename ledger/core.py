from __future__ import annotations

import os

from .fx import apply_fx, fetch_fx_rates
from .models import KNOWN_CURRENCIES, SIDE_MAP, Anomaly, Trade
from .output import fmt_fixed, fmt_plain, write_outputs
from .parsing import (
    build_trade,
    clean_ticker,
    normalize_side,
    parse_csv_a,
    parse_csv_b,
    parse_decimal_style,
    parse_dt_a,
    parse_dt_b,
    parse_dt_c,
    parse_json_c,
)
from .pnl import compute_pnl
from .processing import filter_duplicates, ledger_order

__all__ = [
    "KNOWN_CURRENCIES",
    "SIDE_MAP",
    "Anomaly",
    "Trade",
    "build_trade",
    "clean_ticker",
    "normalize_side",
    "parse_csv_a",
    "parse_csv_b",
    "parse_decimal_style",
    "parse_dt_a",
    "parse_dt_b",
    "parse_dt_c",
    "parse_json_c",
    "fetch_fx_rates",
    "apply_fx",
    "filter_duplicates",
    "ledger_order",
    "compute_pnl",
    "fmt_plain",
    "fmt_fixed",
    "write_outputs",
    "run",
]


def run(input_dir: str, out_dir: str) -> None:
    trades: list[Trade] = []
    anomalies: list[Anomaly] = []

    for fname, parser in (
        ("broker_a.csv", parse_csv_a),
        ("broker_b.csv", parse_csv_b),
        ("broker_c.json", parse_json_c),
    ):
        t, a = parser(os.path.join(input_dir, fname))
        trades.extend(t)
        anomalies.extend(a)

    trades = filter_duplicates(trades, anomalies)
    trades = ledger_order(trades)
    apply_fx(trades)

    pnl_rows, sell_anomalies = compute_pnl(trades)
    anomalies.extend(sell_anomalies)

    write_outputs(trades, pnl_rows, anomalies, out_dir)