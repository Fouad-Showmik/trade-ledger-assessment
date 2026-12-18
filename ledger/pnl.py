from __future__ import annotations

from collections import defaultdict, deque
from decimal import Decimal
from typing import Any

from .models import Anomaly, Trade


def compute_pnl(trades: list[Trade]) -> tuple[list[dict[str, Any]], list[Anomaly]]:
    by_ticker: dict[str, list[Trade]] = defaultdict(list)
    for t in trades:
        by_ticker[t.ticker].append(t)

    rows: list[dict[str, Any]] = []
    anomalies: list[Anomaly] = []

    for ticker in sorted(by_ticker):
        lots: deque[list[Decimal]] = deque()
        buys = sells = 0
        qty_bought = qty_sold = matched_sold = Decimal("0")
        realized = Decimal("0")
        fees = Decimal("0")

        for t in by_ticker[ticker]:
            fees += t.fee_usd

            if t.side == "BUY":
                buys += 1
                qty_bought += t.quantity
                lots.append([t.quantity, t.price_usd])
                continue

            sells += 1
            qty_sold += t.quantity

            remaining = t.quantity
            matched_this = Decimal("0")

            while remaining > 0 and lots:
                lot_qty, lot_price = lots[0]
                take = min(remaining, lot_qty)

                realized += take * (t.price_usd - lot_price)
                matched_this += take
                remaining -= take

                if take == lot_qty:
                    lots.popleft()
                else:
                    lots[0][0] = lot_qty - take

            matched_sold += matched_this

            if remaining > 0:
                anomalies.append(
                    Anomaly(t.source_file, t.source_row, "sell_exceeds_holdings", t.raw)
                )

        realized -= fees
        open_quantity = qty_bought - matched_sold

        rows.append(
            {
                "ticker": ticker,
                "buys": buys,
                "sells": sells,
                "quantity_bought": qty_bought,
                "quantity_sold": qty_sold,
                "realized_pnl_usd": realized,
                "fees_usd": fees,
                "open_quantity": open_quantity,
            }
        )

    return rows, anomalies