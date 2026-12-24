import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from fintech_pipeline.money import ASSET_DECIMALS, from_minor_units, to_minor_units

ROOT_DIR = Path(__file__).resolve().parents[2]
CLEAN_CSV = ROOT_DIR / "output" / "transactions_clean.csv"
EXTERNAL = "EXTERNAL"

# Column names in the clean file
col_tx_id = "tx_id"
col_wallet = "wallet_id"
col_type = "type"
col_asset = "asset"
col_amount = "amount"
col_timestamp = "timestamp"
col_status = "status"

required_columns = [
    "tx_id",
    "wallet_id",
    "type",
    "asset",
    "amount",
    "timestamp",
    "status",
]


@dataclass(frozen=True)
class LedgerEntry:
    tx_id: str
    account: str
    asset: str
    amount_minor: int


class LedgerImbalanceError(Exception):
    """Raised when a transaction's entries do not sum to zero"""


def load_transactions(path: Path):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing = [c for c in required_columns if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(missing)}")
        return list(reader)


def build_entries(transaction: dict) -> list[LedgerEntry]:
    """Turn one transaction into ledger entries. Only completed deposits and withdrawals create entries"""
    status = str(transaction.get(col_status, "")).strip().lower()
    tx_type = str(transaction.get(col_type, "")).strip().lower()

    if status != "completed" or tx_type not in ("deposit", "withdrawal"):
        return []

    tx_id = str(transaction.get(col_tx_id) or "").strip()
    wallet = str(transaction.get(col_wallet) or "").strip()
    asset = str(transaction.get(col_asset) or "").strip()

    try:
        decimals = ASSET_DECIMALS[asset]
    except KeyError:
        raise ValueError(f"Transaction {tx_id}: unknown asset {asset!r}") from None

    amount = to_minor_units(transaction[col_amount], decimals)
    if amount < 0:
        raise ValueError(f"Transaction {tx_id}: amount must be positive")

    wallet_change = amount if tx_type == "deposit" else -amount

    return [
        LedgerEntry(tx_id, wallet, asset, wallet_change),
        LedgerEntry(tx_id, EXTERNAL, asset, -wallet_change),
    ]


def calculate_balance(entries) -> dict[tuple[str, str], int]:
    """Sum amount_minor for each account"""
    balances: dict[tuple[str, str], int] = defaultdict(int)
    for entry in entries:
        balances[(entry.account, entry.asset)] += entry.amount_minor
    return dict(balances)


def check_ledger_balanced(entries):
    """Group must add up to exactly zero"""
    totals: dict[tuple[str, str], int] = defaultdict(int)
    for entry in entries:
        totals[(entry.tx_id, entry.asset)] += entry.amount_minor

    unbalanced = {key: total for key, total in totals.items() if total != 0}
    if unbalanced:
        details = ", ".join(
            f"{tx_id} ({asset}: off by {total} minor units)"
            for (tx_id, asset), total in sorted(unbalanced.items())
        )
        raise LedgerImbalanceError(f"Ledger out of balance for: {details}")


def find_overdrafts(balances):
    """Wallets with a negative balance."""
    return {
        (account, asset): balance
        for (account, asset), balance in balances.items()
        if account != EXTERNAL and balance < 0
    }


def _format(account_asset: tuple[str, str], minor: int):
    account, asset = account_asset
    return f"{account:<20} {asset:<6} {from_minor_units(minor, ASSET_DECIMALS[asset])}"


def main(path: Path = CLEAN_CSV):
    try:
        transactions = load_transactions(Path(path))
        entries = [e for tx in transactions for e in build_entries(tx)]
        check_ledger_balanced(entries)
    except FileNotFoundError:
        print(f"File not found: {path}. Run the pipeline first", file=sys.stderr)
        return 1
    except (OSError, ValueError, LedgerImbalanceError) as error:
        print(f"Ledger failed: {error}", file=sys.stderr)
        return 1

    balances = calculate_balance(entries)

    print(f"{len(transactions)} transactions -> {len(entries)} ledger entries \n")
    print("Wallet balances")

    for key in sorted(k for k in balances if k[0] != EXTERNAL):
        print(" " + _format(key, balances[key]))

    overdrafts = find_overdrafts(balances)
    print("\nOverdrafts")
    if overdrafts:
        for key in sorted(overdrafts):
            print(" " + _format(key, overdrafts[key]))
    else:
        print("None")

    return 0


if __name__ == "__main__":
    sys.exit(main())
