import sys
from pathlib import Path

import psycopg

from fintech_pipeline.file_io import load_csv
from fintech_pipeline.ledger import build_entries, calculate_balance
from fintech_pipeline.money import ASSET_DECIMALS, from_minor_units
from fintech_pipeline.sql.db import get_connection

ROOT_DIR = Path(__file__).resolve().parents[2]
SQL_PATH = Path(__file__).resolve().parent / "sql" / "wallet_balances.sql"
EXTERNAL = "EXTERNAL"


def fetch_wallet_balances(conn, sql_path):
    """Fetches wallet balances from PostgreSQL"""
    query = Path(sql_path).read_text()

    with conn.cursor() as cur:
        cur.execute(query)
        return {
            (wallet_id, asset): int(balance)
            for wallet_id, asset, balance in cur.fetchall()
        }


def diff_balances(sql_balances, python_balances):
    """Compare SQL and Python balances"""

    differences = []
    all_keys = sorted(sql_balances.keys() | python_balances.keys())

    for wallet_id, asset in all_keys:
        sql_value = sql_balances.get((wallet_id, asset))
        python_value = python_balances.get((wallet_id, asset))

        if sql_value != python_value:
            differences.append(
                {
                    "wallet_id": wallet_id,
                    "asset": asset,
                    "sql": sql_value,
                    "python": python_value,
                }
            )
    return differences


def get_ledger_balances(input_path: Path):
    """Calculate python balance using existing ledger balance"""
    dataframe = load_csv(input_path)
    rows = dataframe.to_dict(orient="records")

    entries = []
    balances = {}

    for row in rows:
        entries.extend(build_entries(row))

    ledger_balances = calculate_balance(entries)

    for (account, asset), balance_minor in ledger_balances.items():
        if account == "EXTERNAL":
            continue
        balances[(account, asset)] = balance_minor

    return balances


def _show(value, asset):
    """Returns missing if amount is None"""
    if value is None:
        return "Missing"
    return str(from_minor_units(value, ASSET_DECIMALS[asset]))


def main():
    input_path = ROOT_DIR / "output" / "transactions_clean.csv"

    conn = None

    try:
        conn = get_connection()
        sql_balances = fetch_wallet_balances(conn, SQL_PATH)
        python_balances = get_ledger_balances(input_path)

        differences = diff_balances(sql_balances, python_balances)

        for diff in differences:
            wallet_id = diff["wallet_id"]
            asset = diff["asset"]
            sql_minor = diff["sql"]
            python_minor = diff["python"]
            sql_amount = _show(sql_minor, asset)
            python_amount = _show(python_minor, asset)

            print(f"\nWallet: {wallet_id}")
            print(f"Asset: {asset}")
            print(f"SQL Balance: {sql_amount}")
            print(f"Python Balance: {python_amount}")

    except RuntimeError as error:
        print(f"Database configuration error: {error}", file=sys.stderr)
        return 1

    except FileNotFoundError as error:
        print(f"File not found: {error}", file=sys.stderr)
        return 1

    except (psycopg.Error, ValueError, KeyError, TypeError) as error:
        print(f"Balance reconciliation failed: {error}", file=sys.stderr)
        return 1

    finally:
        if conn is not None:
            conn.close()

    if not differences:
        print("All wallet balances agree between SQL and Python")
        return 0

    print(f"Found {len(differences)} balance discrepancies")

    return 1


if __name__ == "__main__":
    sys.exit(main())
