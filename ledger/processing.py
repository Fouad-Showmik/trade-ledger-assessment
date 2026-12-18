from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from .models import Anomaly, Trade


def filter_duplicates(trades: list[Trade], anomalies: list[Anomaly]) -> list[Trade]:
    kept: list[Trade] = []
    seen: dict[tuple, list[datetime]] = defaultdict(list)

    for t in trades:
        key = (t.broker, t.ticker, t.side, t.quantity, t.price)
        is_dup = False
        for prev_dt in seen.get(key, []):
            if abs((t.executed_at - prev_dt).total_seconds()) <= 1:
                is_dup = True
                break

        if is_dup:
            anomalies.append(Anomaly(t.source_file, t.source_row, "duplicate", t.raw))
        else:
            kept.append(t)
            seen[key].append(t.executed_at)

    return kept


def ledger_order(trades: list[Trade]) -> list[Trade]:
    return sorted(trades, key=lambda t: (t.executed_at_utc, t.trade_id))