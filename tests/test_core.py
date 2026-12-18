import unittest
from datetime import datetime, timezone
from decimal import Decimal

from ledger.core import (
    Anomaly,
    Trade,
    clean_ticker,
    compute_pnl,
    filter_duplicates,
    parse_decimal_style,
)


def mk(
    *,
    row=1,
    side="BUY",
    qty="10",
    price="100",
    fee="1",
    ticker="AAPL",
    broker="A",
    dt=None,
):
    return Trade(
        broker=broker,
        source_file="broker_a.csv",
        source_row=row,
        raw="raw",
        executed_at=dt or datetime(2026, 4, 1, tzinfo=timezone.utc),
        ticker=ticker,
        side=side,
        quantity=Decimal(qty),
        price=Decimal(price),
        currency="USD",
        fee=Decimal(fee),
        price_usd=Decimal(price),
        fee_usd=Decimal(fee),
        fx_rate=Decimal("1"),
        fx_date="2026-04-01",
    )


class TestParsing(unittest.TestCase):
    def test_decimal_comma_and_spaces(self):
        self.assertEqual(parse_decimal_style("1 179,46", "b"), Decimal("1179.46"))
        self.assertEqual(parse_decimal_style("82,80", "b"), Decimal("82.80"))

    def test_ticker_suffix(self):
        self.assertEqual(clean_ticker(" sap.de "), "SAP")
        self.assertEqual(clean_ticker("AAPL.US"), "AAPL")
        self.assertEqual(clean_ticker(""), "")


class TestDuplicates(unittest.TestCase):
    def test_duplicate_within_one_second(self):
        anomalies = []
        a = mk(row=1, dt=datetime(2026, 4, 1, 0, 0, 0, tzinfo=timezone.utc))
        b = mk(row=2, dt=datetime(2026, 4, 1, 0, 0, 1, tzinfo=timezone.utc))
        c = mk(row=3, dt=datetime(2026, 4, 1, 0, 0, 2, tzinfo=timezone.utc))
        kept = filter_duplicates([a, b, c], anomalies)
        self.assertEqual([t.source_row for t in kept], [1, 3])
        self.assertEqual([x.reason for x in anomalies], ["duplicate"])


class TestFifo(unittest.TestCase):
    def test_fifo_and_sell_exceeds_holdings(self):
        buy = mk(row=1, side="BUY", qty="10", price="100", fee="1")
        sell = mk(row=2, side="SELL", qty="15", price="110", fee="2")
        rows, anomalies = compute_pnl([buy, sell])
        row = rows[0]

        self.assertEqual(row["buys"], 1)
        self.assertEqual(row["sells"], 1)
        self.assertEqual(row["quantity_bought"], Decimal("10"))
        self.assertEqual(row["quantity_sold"], Decimal("15"))
        self.assertEqual(row["open_quantity"], Decimal("0"))
        self.assertEqual(row["realized_pnl_usd"], Decimal("97"))
        self.assertEqual(row["fees_usd"], Decimal("3"))
        self.assertEqual(anomalies[0].reason, "sell_exceeds_holdings")


if __name__ == "__main__":
    unittest.main()