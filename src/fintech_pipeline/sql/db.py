import csv
import os
import sys
from decimal import InvalidOperation
from pathlib import Path

import psycopg

from fintech_pipeline.money import ASSET_DECIMALS, to_minor_units

ROOT_DIR = Path(__file__).resolve().parents[3]
REQUIRED_ENV = ["PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD"]

INSERT_SQL = """
    INSERT INTO transactions
        (tx_id, wallet_id, type, asset, status, amount_minor, created_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (tx_id) DO NOTHING
"""
def get_connection():
    """Create a PostgreSQL connection using environment variables"""
    missing = [name for name in REQUIRED_ENV if not os.environ.get(name, "").strip()]
    if missing:
        raise RuntimeError(
            f"Missing environment variable(s): {', '.join(missing)}"
        )
    
    return psycopg.connect(
        host = os.environ["PGHOST"],
        port = os.environ["PGPORT"],
        dbname = os.environ["PGDATABASE"],
        user = os.environ["PGUSER"],
        password = os.environ["PGPASSWORD"]
    )

def _to_params(row):
    asset = row["asset"].strip().upper()

    if asset not in ASSET_DECIMALS:
        raise ValueError(f"Unsupported asset for {row['tx_id']}: {asset}")

    try:
        amount_minor = to_minor_units(row["amount"], ASSET_DECIMALS[asset])
    except InvalidOperation:
        raise ValueError(f"Invalid amount for {row['tx_id']}: {row['amount']!r}")

    return(
        row["tx_id"],
        row["wallet_id"],
        row["type"],
        asset,
        row["status"],
        amount_minor,
        row.get("timestamp") or None
    )

def load_transactions(conn, rows):
    params = [_to_params(row) for row in rows]

    with conn.cursor() as cur:
        cur.executemany(INSERT_SQL, params)
        inserted = cur.rowcount
    conn.commit()
    return inserted

def apply_schema(conn, path):
    with conn.cursor() as cur:
        cur.execute(Path(path).read_text())
    conn.commit()

def main():
    transaction_path = ROOT_DIR / "output" / "transactions_clean.csv"
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    try:
        with open(transaction_path, newline = "") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        with get_connection() as conn:
            apply_schema(conn, schema_path)
            inserted = load_transactions(conn, rows)
    except (FileNotFoundError, RuntimeError, ValueError, psycopg.Error) as exc:
        print(f"error: {exc}", file = sys.stderr)
        sys.exit(1)
        
    print(f"Inserted {inserted} of {len(rows)}")

if __name__ == "__main__":
    main()