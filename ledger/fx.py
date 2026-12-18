from __future__ import annotations

import json
from bisect import bisect_right
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from urllib.request import urlopen

from .models import Trade


def _get_json(url: str) -> Any:
    with urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_fx_rates(
    dates_by_ccy: dict[str, set[date]],
) -> dict[str, list[tuple[date, Decimal]]]:
    out: dict[str, list[tuple[date, Decimal]]] = {}

    for ccy, dates in dates_by_ccy.items():
        if ccy == "USD" or not dates:
            continue

        start = min(dates) - timedelta(days=14)
        end = max(dates)
        url = (
            f"https://api.frankfurter.dev/v1/"
            f"{start.isoformat()}..{end.isoformat()}?from={ccy}&to=USD"
        )
        data = _get_json(url)
        rates = data.get("rates", {})

        rows: list[tuple[date, Decimal]] = []
        for d, obj in rates.items():
            if isinstance(obj, dict) and "USD" in obj:
                rows.append((date.fromisoformat(d), Decimal(str(obj["USD"]))))

        rows.sort()
        if not rows:
            raise RuntimeError(f"No FX rates returned for {ccy}")
        out[ccy] = rows

    return out


def apply_fx(trades: list[Trade]) -> None:
    dates_by_ccy: dict[str, set[date]] = defaultdict(set)

    for t in trades:
        d = t.executed_at.date()
        if t.currency == "USD":
            t.fx_rate = Decimal("1")
            t.fx_date = d.isoformat()
        else:
            dates_by_ccy[t.currency].add(d)

    rates = fetch_fx_rates(dates_by_ccy)

    for t in trades:
        if t.currency == "USD":
            t.price_usd = t.price
            t.fee_usd = t.fee
            continue

        arr = rates[t.currency]
        rate_dates = [x[0] for x in arr]
        idx = bisect_right(rate_dates, t.executed_at.date()) - 1
        if idx < 0:
            raise RuntimeError(
                f"No earlier FX rate for {t.currency} on {t.executed_at.date()}"
            )

        fx_date, rate = arr[idx]
        t.fx_rate = rate
        t.fx_date = fx_date.isoformat()
        t.price_usd = t.price * rate
        t.fee_usd = t.fee * rate