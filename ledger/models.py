from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

KNOWN_CURRENCIES = {"USD", "EUR", "PLN", "CHF", "GBP"}
SIDE_MAP = {"BUY": "BUY", "B": "BUY", "SELL": "SELL", "S": "SELL"}


@dataclass
class Anomaly:
    source_file: str
    source_row: int
    reason: str
    raw: str


@dataclass
class Trade:
    broker: str
    source_file: str
    source_row: int
    raw: str
    executed_at: datetime
    ticker: str
    side: str
    quantity: Decimal
    price: Decimal
    currency: str
    fee: Decimal
    price_usd: Decimal = field(default=Decimal("0"))
    fee_usd: Decimal = field(default=Decimal("0"))
    fx_rate: Decimal = field(default=Decimal("1"))
    fx_date: str = ""

    @property
    def trade_id(self) -> str:
        return f"{self.broker}-{self.source_row}"

    @property
    def executed_at_utc(self) -> str:
        return self.executed_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")