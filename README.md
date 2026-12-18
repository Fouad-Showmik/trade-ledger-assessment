# Multi-broker trade ledger

Install: Python 3.11+ only; no third-party dependencies.
Run: `python -m ledger --input data/ --out output/`
Tests: `python -m unittest discover -s tests`
Outputs: `output/ledger.csv`, `output/pnl.csv`, `output/anomalies.csv`.
FX is fetched from `https://api.frankfurter.dev/v1` in at most 4 range calls per run.