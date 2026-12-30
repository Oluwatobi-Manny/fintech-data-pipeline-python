# Fintech Data Pipeline (Python)

[![CI](https://github.com/Oluwatobi-Manny/fintech-data-pipeline-python/actions/workflows/ci.yml/badge.svg)](https://github.com/Oluwatobi-Manny/fintech-data-pipeline-python/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A transaction-processing pipeline for a fictional wallet and exchange app that handles NGN, USDT and BTC. It validates raw transactions, quarantines bad data instead of dropping it, checks a double-entry ledger, flags suspicious activity, reconciles against a provider statement, and loads the result into PostgreSQL, where SQL balances are cross-checked against the Python ledger.

> **All data in this repository is synthetic.** The monitoring rules are learning illustrations, not compliance advice.

Built as part of a daily-commit learning project. Each step has a short write-up in [`docs/`](docs/README.md).

---

## What it does

| Stage | What happens | Output |
|---|---|---|
| **Ingest** | Validates every row (required fields, amounts, statuses), separates clean rows, rejected rows and duplicated IDs | `transactions_clean.csv`, `transactions_rejected.csv`, `transactions_duplicates.csv` |
| **Ledger check** | Builds double-entry ledger entries, verifies every transaction balances to zero, calculates wallet balances, detects overdrafts | console report, non-zero exit on imbalance |
| **Monitoring rules** | Flags large transactions, frequent withdrawals and frequent initiated deposits for human review | `flags.csv` |
| **Reconciliation** | Compares internal records with a provider statement: missing on either side, or amount mismatch | `reconciliation_report.json` |
| **Database load** | Idempotent load into PostgreSQL using `ON CONFLICT DO NOTHING` | `transactions` table |
| **SQL cross-check** | Computes wallet balances in SQL and compares them with the Python ledger | console report, non-zero exit on difference |

`fintech-pipeline` runs the offline stages in order and prints a summary with the status and duration of each.

## Architecture

```mermaid
flowchart LR
    RAW["data/transactions.csv"] --> ING["ingest and validate"]
    ING --> CLEAN["transactions_clean.csv"]
    ING --> REJ["transactions_rejected.csv"]
    ING --> DUP["transactions_duplicates.csv"]

    CLEAN --> LED["ledger check"]
    CLEAN --> RULES["monitoring rules"]
    RULES --> FLAGS["flags.csv"]

    INT["internal_sample.csv"] --> REC["reconciliation"]
    PRV["provider_sample.csv"] --> REC
    REC --> REP["reconciliation_report.json"]

    CLEAN --> LOAD["idempotent load"]
    LOAD --> PG[("PostgreSQL")]
    PG --> XCHK["SQL vs ledger balances"]
    LED --> XCHK
```

## Quickstart

```bash
git clone https://github.com/Oluwatobi-Manny/fintech-data-pipeline-python.git
cd fintech-data-pipeline-python

python -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
```

Run every offline stage:

```bash
fintech-pipeline                 # stop at the first failed stage
fintech-pipeline --keep-going    # run all stages even if one fails
```

Each stage can also run on its own, from the project root:

```bash
python -m fintech_pipeline --input data/transactions.csv --output-dir output
python -m fintech_pipeline.ledger
python -m fintech_pipeline.rules
python -m fintech_pipeline.reconciliation
```

### Example output

```text
Ingestion complete:
 20 total,
 16 clean,
 2 rejected,
 2 duplicates.
16 transactions -> 12 ledger entries

Wallet balances
 W001                 NGN    150000.00
 W002                 USDT   300.000000
 W003                 NGN    75000.00
 W004                 BTC    0.01250000
 W004                 NGN    95000.00

Overdrafts
None
Total Flags: 0
Flags saved to: /home/usr/projects/fintech-data-pipeline-python/output/flags.csv
Reconciliation complete: 4 matched, 1 missing in provider, 1 missing internally, 1 amount mismatches.
Report saved to: /home/usr/projects/fintech-data-pipeline-python/src/fintech_pipeline/output/reconciliation_report.json

 Pipeline Summary:
   ingest     OK       0.04s
   ledger     OK       0.01s
   rules      OK       0.01s
   reconcile  FAILED   0.01s
```

The bundled reconciliation sample data contains deliberate mismatches, so that stage reports `FAILED` and the overall exit code is `1`. That is the intended demonstration of a loud failure.

### With PostgreSQL (optional)

```bash
docker run --name fintech-pg -e POSTGRES_PASSWORD=your_password_here -e POSTGRES_DB=fintech \
    -p 5433:5432 -d postgres:16

cp .env.example .env             # then edit the values; .env is git-ignored
set -a; source .env; set +a

python -m fintech_pipeline.sql.db      # create the schema and load transactions
python -m fintech_pipeline.queries     # compare SQL balances with the ledger
```

Running the loader a second time inserts `0` rows, because the load is idempotent.

### Tests, lint and CI

```bash
pytest -v
ruff check .
```

`make test`, `make lint` and `make run` do the same. GitHub Actions runs lint and tests on every push and pull request to `main`.

## Generated files

| File | Contents |
|---|---|
| `output/transactions_clean.csv` | valid transactions with unique IDs |
| `output/transactions_rejected.csv` | invalid rows, with an `error` column explaining why |
| `output/transactions_duplicates.csv` | every row belonging to a duplicated transaction ID |
| `output/flags.csv` | monitoring flags, each with a recorded reason |
| `output/reconciliation_report.json` | matched, missing and mismatched transactions |

## Project layout

```text
.
├── data/                      synthetic input files
├── docs/                      one short article per step
├── src/fintech_pipeline/
│   ├── money.py               decimal and minor-unit helpers
│   ├── validation.py          row validation and custom exceptions
│   ├── file_io.py             CSV loading and saving
│   ├── pipeline.py            ingest: clean, rejected, duplicates
│   ├── ledger.py              double-entry ledger and balances
│   ├── idempotency.py         processed-ID state for safe re-runs
│   ├── reconciliation.py      internal vs provider comparison
│   ├── rules.py               transaction monitoring rules
│   ├── queries.py             SQL vs ledger balance check
│   ├── prices.py              spot prices with retry and backoff
│   ├── run_all.py             orchestrator and console script
│   └── sql/                   schema, wallet-balance query, database helpers
├── tests/
├── Makefile
└── pyproject.toml
```

## Design decisions

- **Money is never a float.** Amounts are strings in, `Decimal` for parsing, and integers in minor units (kobo, satoshi) for storage and comparison, so `1000.0` and `1000.00` are the same amount and rounding errors cannot appear.
- **Quarantine, don't drop.** Rejected rows and duplicated IDs go to their own files with reasons, so nothing disappears silently and every number reconciles: total = clean + rejected + duplicates.
- **Every re-run is safe.** Ingestion keys on `tx_id`, the processed-ID file guards batches, and the database load uses `ON CONFLICT DO NOTHING`. State is saved only after a batch succeeds. See [idempotency](docs/10-idempotency.md) and [database-level idempotency](docs/12-database-idempotency.md).
- **Double-entry ledger.** Each completed deposit or withdrawal produces two entries that must sum to zero per transaction and asset. See [the ledger write-up](docs/09-double-entry-ledger.md).
- **Failures exit non-zero; flags do not.** A broken pipeline or a reconciliation difference exits `1` so a scheduler or CI job can react. A monitoring flag means "a human should look", not "the pipeline is broken", so it exits `0`. See [monitoring](docs/14-transaction-monitoring.md) and [reconciliation](docs/11-reconciliation.md).
- **Aggregate in the database, verify in code.** Balances are computed in SQL and independently by the ledger; any disagreement is reported. See [SQL vs Python aggregation](docs/13-sql-vs-python-aggregation.md).
- **No blanket `except Exception`.** Each stage catches the errors it expects. A bug in the code crashes loudly instead of being recorded as "bad data".

## Limitations and next steps

- Synthetic data only, and small sample files. There are no performance claims.
- The monitoring rules are simple thresholds and daily counts. They are illustrations, not a compliance programme.
- Data paths are computed relative to the repository, so use an editable install (`pip install -e .`). A regular install would need a configurable data directory.
- Orchestration is a plain script. A scheduler such as Airflow is the natural next step. See [orchestration](docs/16-pipeline-orchestration.md).
- The database stages run on their own and are not yet part of `fintech-pipeline`.

## Testing

The project includes unit tests and PostgreSQL integration tests.

- **Unit tests** run without a database and cover transaction validation, processing, ledger calculations, reconciliation, and business rules.
- **Integration tests** require a running PostgreSQL database and verify database loading, idempotency, stored values, and SQL/Python balance consistency. They run against PostgreSQL in CI.

Run unit tests:

```bash
pytest -v -m "not integration"
```

Run PostgreSQL integration tests:

```bash
pytest -v -m integration
```

Integration tests require the following environment variables:

- `PGHOST`
- `PGPORT`
- `PGDATABASE` (must be `fintech_test`)
- `PGUSER`
- `PGPASSWORD`

## License

MIT. See [LICENSE](LICENSE).

Built by Oluwatobi ([GitHub](https://github.com/Oluwatobi-Manny)).
