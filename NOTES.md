# Notes

## Assumptions forced by the data
- Broker A `Commission` is the fee; missing/blank fee becomes `0`.
- Broker B decimal commas and space thousands separators are normalized before Decimal parsing.
- Exchange suffixes are removed by taking the text before the first `.` after uppercasing/stripping.
- Broker C side tokens `B`/`S` are treated as BUY/SELL; `hold` is `bad_side`.
- Duplicate detection is done in source order per broker using exact Decimal equality for quantity/price and `abs(delta) <= 1s`.
- FX uses the UTC date; non-USD rates use the latest earlier available ECB date.
- `sell_exceeds_holdings` rows remain in the ledger; only the matched part affects FIFO P&L.
- broker_a.csv starts with a UTF-8 BOM (`\ufeffDate`) and has two stray blank lines mid-file; read with `utf-8-sig`, blanks counted for `source_row` but not flagged.
- Broker C repeats `fill_id` C-1003-1 four times within 1 s (qty 10, price 104.98); only the first survives.

## What I'd do next
- Add a small FX cache file keyed by currency/date to avoid repeated range calls across runs.
- Add property/fuzz tests around malformed CSV quoting and odd JSON shapes.
- Add stricter header validation and a `--strict` mode that fails on any anomaly.

## Time spent
~1h10m including implementation, tests and write-up.