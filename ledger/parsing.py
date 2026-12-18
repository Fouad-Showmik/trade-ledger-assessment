from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from .models import KNOWN_CURRENCIES, SIDE_MAP, Anomaly, Trade


def clean_ticker(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    if not s:
        return ""
    return s.split(".", 1)[0].strip()


def normalize_side(raw: Any) -> str | None:
    return SIDE_MAP.get(str(raw or "").strip().upper())


def parse_decimal_style(value: Any, style: str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise InvalidOperation
    if isinstance(value, (int, float)):
        return Decimal(str(value))

    s = str(value).strip()
    if not s:
        raise InvalidOperation

    if style == "a":
        s = s.replace(" ", "").replace(",", "")
    elif style == "b":
        s = s.replace(" ", "").replace("\u00a0", "").replace(",", ".")
    else:
        s = s.replace(" ", "")

    return Decimal(s)


def parse_dt_a(s: str) -> datetime:
    return datetime.strptime(s.strip(), "%m/%d/%Y").replace(tzinfo=timezone.utc)


def parse_dt_b(s: str) -> datetime:
    return datetime.strptime(s.strip(), "%d.%m.%Y").replace(tzinfo=timezone.utc)


def parse_dt_c(s: str) -> datetime:
    s = s.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def build_trade(
    *,
    broker: str,
    source_file: str,
    source_row: int,
    raw: str,
    dt: datetime | None,
    ticker_raw: Any,
    side_raw: Any,
    quantity_raw: Any,
    price_raw: Any,
    fee_raw: Any,
    currency_raw: Any,
    number_style: str,
) -> tuple[Trade | None, Anomaly | None]:
    def bad(reason: str) -> tuple[None, Anomaly]:
        return None, Anomaly(source_file, source_row, reason, raw)

    if dt is None:
        return bad("bad_date")

    ticker = clean_ticker(ticker_raw)
    if not ticker:
        return bad("missing_ticker")

    side = normalize_side(side_raw)
    if side is None:
        return bad("bad_side")

    currency = str(currency_raw or "").strip().upper()
    if currency not in KNOWN_CURRENCIES:
        return bad("unknown_currency")

    try:
        quantity = parse_decimal_style(quantity_raw, number_style)
    except (InvalidOperation, ValueError):
        return bad("unparseable_number")

    try:
        price = parse_decimal_style(price_raw, number_style)
    except (InvalidOperation, ValueError):
        return bad("unparseable_number")

    if fee_raw is None or str(fee_raw).strip() == "":
        fee = Decimal("0")
    else:
        try:
            fee = parse_decimal_style(fee_raw, number_style)
        except (InvalidOperation, ValueError):
            return bad("unparseable_number")

    if quantity <= 0:
        return bad("non_positive_quantity")
    if price <= 0:
        return bad("non_positive_price")

    return (
        Trade(
            broker=broker,
            source_file=source_file,
            source_row=source_row,
            raw=raw,
            executed_at=dt.astimezone(timezone.utc),
            ticker=ticker,
            side=side,
            quantity=quantity,
            price=price,
            currency=currency,
            fee=fee,
        ),
        None,
    )


def parse_csv_a(path: str) -> tuple[list[Trade], list[Anomaly]]:
    trades: list[Trade] = []
    anomalies: list[Anomaly] = []
    source_file = os.path.basename(path)

    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = f.readlines()

    for lineno, line in enumerate(lines, start=1):
        if lineno == 1:
            continue
        raw = line.rstrip("\r\n")
        if raw.strip() == "":
            continue

        try:
            row = next(csv.reader([raw]))
        except Exception:
            anomalies.append(Anomaly(source_file, lineno, "unparseable_number", raw))
            continue

        if len(row) < 6:
            anomalies.append(Anomaly(source_file, lineno, "unparseable_number", raw))
            continue

        date_s, symbol, side, qty, price, fee = row[:6]
        try:
            dt = parse_dt_a(date_s)
        except Exception:
            dt = None

        trade, anomaly = build_trade(
            broker="A",
            source_file=source_file,
            source_row=lineno,
            raw=raw,
            dt=dt,
            ticker_raw=symbol,
            side_raw=side,
            quantity_raw=qty,
            price_raw=price,
            fee_raw=fee,
            currency_raw="USD",
            number_style="a",
        )
        if trade:
            trades.append(trade)
        if anomaly:
            anomalies.append(anomaly)

    return trades, anomalies


def parse_csv_b(path: str) -> tuple[list[Trade], list[Anomaly]]:
    trades: list[Trade] = []
    anomalies: list[Anomaly] = []
    source_file = os.path.basename(path)

    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = f.readlines()

    for lineno, line in enumerate(lines, start=1):
        if lineno == 1:
            continue
        raw = line.rstrip("\r\n")
        if raw.strip() == "":
            continue

        try:
            row = next(csv.reader([raw], delimiter=";"))
        except Exception:
            anomalies.append(Anomaly(source_file, lineno, "unparseable_number", raw))
            continue

        if len(row) < 7:
            anomalies.append(Anomaly(source_file, lineno, "unparseable_number", raw))
            continue

        date_s, symbol, side, qty, price, currency, fee = row[:7]
        try:
            dt = parse_dt_b(date_s)
        except Exception:
            dt = None

        trade, anomaly = build_trade(
            broker="B",
            source_file=source_file,
            source_row=lineno,
            raw=raw,
            dt=dt,
            ticker_raw=symbol,
            side_raw=side,
            quantity_raw=qty,
            price_raw=price,
            fee_raw=fee,
            currency_raw=currency,
            number_style="b",
        )
        if trade:
            trades.append(trade)
        if anomaly:
            anomalies.append(anomaly)

    return trades, anomalies


def parse_json_c(path: str) -> tuple[list[Trade], list[Anomaly]]:
    trades: list[Trade] = []
    anomalies: list[Anomaly] = []
    source_file = os.path.basename(path)

    with open(path, encoding="utf-8") as f:
        doc = json.load(f)

    fill_no = 0
    for order in doc.get("orders", []):
        symbol = order.get("symbol")
        side = order.get("side")
        currency = order.get("currency")
        for fill in order.get("fills", []):
            fill_no += 1
            raw = json.dumps(fill, ensure_ascii=False, separators=(",", ":"))

            try:
                dt = parse_dt_c(str(fill.get("executed_at", "")))
            except Exception:
                dt = None

            trade, anomaly = build_trade(
                broker="C",
                source_file=source_file,
                source_row=fill_no,
                raw=raw,
                dt=dt,
                ticker_raw=symbol,
                side_raw=side,
                quantity_raw=fill.get("quantity"),
                price_raw=fill.get("price"),
                fee_raw=fill.get("fee", 0),
                currency_raw=currency,
                number_style="c",
            )
            if trade:
                trades.append(trade)
            if anomaly:
                anomalies.append(anomaly)

    return trades, anomalies