from __future__ import annotations

import csv
import os
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from .models import Anomaly, Trade
from .processing import ledger_order


def fmt_plain(d: Decimal) -> str:
    s = format(d.normalize(), "f")
    return "0" if s == "-0" else s


def fmt_fixed(d: Decimal, places: int) -> str:
    q = d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return f"{q:.{places}f}"


def write_outputs(
    trades: list[Trade],
    pnl_rows: list[dict[str, Any]],
    anomalies: list[Anomaly],
    out_dir: str,
) -> None:
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "ledger.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "trade_id",
                "broker",
                "executed_at_utc",
                "ticker",
                "side",
                "quantity",
                "price",
                "currency",
                "fee",
                "price_usd",
                "fee_usd",
                "fx_rate",
                "fx_date",
                "source_file",
                "source_row",
            ]
        )
        for t in ledger_order(trades):
            w.writerow(
                [
                    t.trade_id,
                    t.broker,
                    t.executed_at_utc,
                    t.ticker,
                    t.side,
                    fmt_plain(t.quantity),
                    fmt_plain(t.price),
                    t.currency,
                    fmt_plain(t.fee),
                    fmt_fixed(t.price_usd, 4),
                    fmt_fixed(t.fee_usd, 4),
                    fmt_fixed(t.fx_rate, 6),
                    t.fx_date,
                    t.source_file,
                    t.source_row,
                ]
            )

    with open(os.path.join(out_dir, "pnl.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "ticker",
                "buys",
                "sells",
                "quantity_bought",
                "quantity_sold",
                "realized_pnl_usd",
                "fees_usd",
                "open_quantity",
            ]
        )
        for row in sorted(pnl_rows, key=lambda r: r["ticker"]):
            w.writerow(
                [
                    row["ticker"],
                    row["buys"],
                    row["sells"],
                    fmt_plain(row["quantity_bought"]),
                    fmt_plain(row["quantity_sold"]),
                    fmt_fixed(row["realized_pnl_usd"], 2),
                    fmt_fixed(row["fees_usd"], 2),
                    fmt_plain(row["open_quantity"]),
                ]
            )

    with open(os.path.join(out_dir, "anomalies.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source_file", "source_row", "reason", "raw"])
        for a in sorted(
            anomalies, key=lambda x: (x.source_file, x.source_row, x.reason)
        ):
            w.writerow([a.source_file, a.source_row, a.reason, a.raw])