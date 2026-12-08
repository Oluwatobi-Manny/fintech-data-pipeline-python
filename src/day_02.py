"""
DAY 2: PYTHON LOOPS, FUNCTIONS AND DICTIONARIES

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use Python 3.12 or newer.
- Use the Python standard library only.
- Transactions are stored as a list of dictionaries.
- Each transaction contains tx_id, wallet_id, type, asset, amount, timestamp and status.
- Transaction amounts are stored as strings, not floats.
- Use Decimal for all monetary calculations. Never use float.
- Transaction types are deposit, withdrawal, transfer and trade.
- Transaction statuses are completed, failed and pending.
- Count all transactions when calculating status totals, regardless of type.
- get_by_type() must return a new list without modifying the original transactions list.
- total_amount() should include all transactions matching the requested asset, regardless of type or status.
- Do not combine amounts from different assets because they have different units and values.
- Build the transaction lookup dictionary using tx_id as the key.
- Assume transaction IDs should be unique. Do not silently overwrite duplicate IDs.
- Keep function definitions and sample data at the top level.
- Put all function calls and execution logic inside main().
- Use if __name__ == "__main__": to prevent execution when imported by another module.
- Use clear function names, type hints and readable output.
"""

import csv
from decimal import Decimal, InvalidOperation

# PROBLEM 1: PRINT EACH TRANSACTION
transaction_path = "data/transactions.csv"
required_columns = [
    "tx_id",
    "wallet_id",
    "type",
    "asset",
    "amount",
    "timestamp",
    "status",
]


def get_transactions(transaction_path: str) -> list[dict[str, str]]:
    with open(transaction_path, newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in required_columns if c not in (reader.fieldnames or [])]

        if missing:
            raise ValueError(f"CSV is missing required column(s): {''.join(missing)}")

        return list(reader)


transactions = get_transactions(transaction_path)


def print_transactions(transactions) -> None:
    for transaction in transactions:
        print(
            f"tx_id: {transaction['tx_id']} |"
            f"wallet_id: {transaction['wallet_id']} |"
            f"type: {transaction['type']} |"
            f"asset: {transaction['asset']} |"
            f"amount: {transaction['amount']} |"
            f"status: {transaction['status']} "
        )


# 2. FILTER TRANSACTIONS BY TYPE


def get_by_type(transactions, tx_type):
    """Returns transaction list by type"""
    filtered_transactions = []
    for transaction in transactions:
        if transaction["type"] == tx_type:
            filtered_transactions.append(transaction)

    return filtered_transactions


# 3. COUNT TRANSACTIONS BY STATUS
def count_by_status(transactions):
    """Count how many transactions belong to each status"""
    status_counts: dict[str, int] = {}

    for transaction in transactions:
        status = transaction["status"]

        if status not in status_counts:
            status_counts[status] = 0

        if status in status_counts:
            status_counts[status] += 1

    return status_counts


# 4. CALCULATE TOTAL AMOUNT BY ASSET
def total_amount(transactions, asset):
    """Returns total amount by asset"""
    total = Decimal("0")

    for transaction in transactions:
        if asset != transaction["asset"]:
            continue
        try:
            amount = Decimal(transaction["amount"])
        except InvalidOperation:
            continue
        total += amount

    return {total}


def amount_by_asset(transactions):
    """Returns total amount by asset"""
    totals: dict[str, Decimal] = {}

    for transaction in transactions:
        asset = transaction["asset"]
        try:
            amount = Decimal(transaction["amount"])
        except InvalidOperation:
            continue
        totals[asset] = totals.get(asset, Decimal("0")) + amount

    return totals


# 5. BUILD A TRANSACTION LOOKUP DICTIONARY
def build_transaction_lookup(transactions):
    """Returns a dictionary that uses tx_id as its key"""
    lookup_id = {}

    for transaction in transactions:
        tx_id = transaction["tx_id"]

        if tx_id in lookup_id:
            raise ValueError(f"Duplicate transaction found: {tx_id}")

        lookup_id[tx_id] = transaction

    return lookup_id


def main():

    print("\n 1. All Transactions")
    print(print_transactions(transactions))

    print("\n 2. Get by type")
    deposit = get_by_type(transactions, "deposit")
    print(deposit)

    print("\n 3. Status Counts")
    count_status = count_by_status(transactions)
    print(count_status)

    print("\n 4. Total amount by asset")
    ngn_amount = total_amount(transactions, "NGN")
    print(f" Total Naira amount {ngn_amount} NGN")

    print("\n 5. Total amount grouped by asset")
    assets_amount = amount_by_asset(transactions)
    print(assets_amount)

    print("\n 6. Direct transaction lookup")
    lookup_id = build_transaction_lookup(transactions)
    tx = lookup_id.get("TX1010")

    if tx:
        print(
            f"{tx['tx_id']}: {tx['type']} {tx['amount']:,.2f} {tx['asset']} ({tx['status']})"
        )
    else:
        print("Transaction not found")


if __name__ == "__main__":
    main()

"""
These are foundational operations in transaction processing.

A fintech data pipeline regularly needs to filter transactions, aggregate amounts, count statuses and 
retrieve individual records. Understanding these operations will prepare you for working with larger 
datasets and eventually using tools such as pandas, SQL, PySpark and streaming systems.
"""
