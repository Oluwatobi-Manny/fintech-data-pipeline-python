"""
DAY 1: PYTHON FOUNDATIONS FOR FINTECH DATA ENGINEERING

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use Python 3.12 or a compatible newer version.
- Use Decimal for all financial calculations. Never use float for monetary values.
- Store transaction amounts in the CSV as text to preserve their original representation.
- Use NGN with 2 decimal places, USDT with 6 decimal places, and BTC with 8 decimal places.
- A transaction is included in deposit totals only when type = 'deposit' and status = 'completed'.
- Failed and pending transactions must not contribute to completed deposit totals.
- Treat negative amounts and blank amounts as invalid transaction records for this exercise.
- A duplicated tx_id is a data quality issue. Report duplicates without silently deleting records.
- Do not allow one bad CSV row to crash the entire script.
- Preserve the original CSV row information in the errors list so invalid records can be investigated.
- Use clear function names, type hints and meaningful variable names.
- Keep data loading, validation, calculations and reporting logically separated.
- The script should be executable from the project root.
"""

import csv
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation

# 1. FLOATS VS DECIMAL

float_result = float(0.1 + 0.2)
print(float_result)
# 0.30000000000000004

decimal_result = Decimal("0.1") + Decimal("0.2")
print(decimal_result)
# 0.3

# Python's Decimal module is the standard for financial calculations because it uses
# base 10 arithmetic to represent numbers exactly as humans write them, preventing the
# silent rounding errors caused by standard binary float types.


# 2. CONVERT BETWEEN MAJOR AND MINOR CURRENCY UNITS
def to_minor_units(amount: str, decimals: int) -> int:
    if not isinstance(decimals, int) or isinstance(decimals, bool) or decimals < 0:
        raise ValueError("decimals must be non-negative")

    try:
        decimal_amount = Decimal(amount)
    except (TypeError, ValueError, ArithmeticError) as error:
        raise ValueError("amount must be a valid decimal string") from error

    if not decimal_amount.is_finite():
        raise ValueError("decimal must be finite")

    sign, digits, exponent = decimal_amount.as_tuple()
    assert isinstance(exponent, int)
    digits = list(digits)
    while len(digits) > 1 and digits[-1] == 0:
        digits.pop()
        exponent += 1
    scaled_exponent = exponent + decimals
    if scaled_exponent < 0:
        raise ValueError("amount has more decimal places than the currency scale")

    coefficient = int("".join(map(str, digits)))
    minor_units = coefficient * 10**scaled_exponent
    return -minor_units if sign and minor_units else minor_units


def from_minor_units(value: int, decimals: int) -> str:
    if not isinstance(decimals, int) or isinstance(decimals, bool) or decimals < 0:
        raise ValueError("decimals must be non-negative")
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("vale must be an integer")

    sign = "-" if value < 0 else ""
    digits = str(abs(value))
    if decimals == 0:
        return f"{sign}{digits}"

    digits = digits.zfill(decimals + 1)
    return f"{sign}{digits[:-decimals]}.{digits[-decimals:]}"


assert from_minor_units(1100, 2) == "11.00"
assert to_minor_units("1000.22", 2) == 100022
assert from_minor_units(5, 4) == "0.0005"


# 3. LOAD THE CSV FILE
def load_transactions(path: str) -> list[dict[str, str]]:
    transactions = []
    with open(path, mode="r", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            transactions.append(row)
    return transactions


data = load_transactions("data/transactions.csv")
print(data)


# 4. CALCULATE COMPLETED DEPOSITS PER ASSET
def sum_by_group(
    transactions: list[dict[str, str]],
    group_col: str,
    amount_col: str,
    type_col: str = "type",
    target_type: str = "deposit",
    status_col: str = "status",
    target_status: str = "completed",
) -> dict[str, Decimal]:
    totals = defaultdict(Decimal)
    for row in transactions:
        is_target_type = row[type_col].strip().lower() == target_type.lower()
        is_status_type = row[status_col].strip().lower() == target_status.lower()

        if is_target_type and is_status_type:
            group = row[group_col]

            amount_value = row[amount_col].strip()
            if not amount_value:
                print(f"Missing value :{row}")
                continue

            amount = Decimal(amount_value)
            totals[group] += amount

    return dict(totals)


completed_deposits_by_assets = sum_by_group(
    data,
    group_col="asset",
    amount_col="amount",
    target_type="deposit",
    target_status="completed",
)

print(completed_deposits_by_assets)

# {'NGN': Decimal('720000.00'), 'USDT': Decimal('500.00'), 'BTC': Decimal('0.0125')}

# 5. DATA LOADING AND VALIDATION
# Make the loading process resilient to bad transaction records.
required_columns = [
    "tx_id",
    "wallet_id",
    "type",
    "asset",
    "amount",
    "timestamp",
    "status",
]
valid_types = ["deposit", "trade", "withdrawal", "transfer"]
valid_assets = ["NGN", "USDT", "BTC"]
valid_statuses = ["completed", "pending", "failed"]
transaction_path = "data/transactions.csv"


# ========== Reading ================
def read_rows(transaction_path):
    with open(transaction_path, newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in required_columns if c not in (reader.fieldnames or [])]

        if missing:
            raise ValueError(f"CSV is missing required column(s): {''.join(missing)}")

        for row in reader:
            yield reader.line_num, row


# ========== Validation ================
def _clean(value):
    """Return stripped string or '' for a None/Blank value"""
    return (value or "").strip()


def _parse_timestamp(text):
    """Returns +00:00 instead of Z in older versions of Python"""
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def validate_row(row):
    """Returns a list of reasons why a row is invalid. Empty list means valid"""
    reasons = []

    if None in row:
        reasons.append("row has more values than expected columns")

    if not _clean(row.get("tx_id")):
        reasons.append("missing tx_id")

    if not _clean(row.get("wallet_id")):
        reasons.append("missing wallet_id")

    tx_type = _clean(row.get("type"))
    if tx_type not in valid_types:
        reasons.append(
            f"invalid transaction type {tx_type!r}"
            if tx_type
            else "missing transaction_type"
        )

    asset_type = _clean(row.get("asset"))
    if asset_type not in valid_assets:
        reasons.append(
            f"invalid asset type {asset_type!r}" if asset_type else "missing asset"
        )

    amount_text = _clean(row.get("amount"))
    if not amount_text:
        reasons.append("blank amount")
    else:
        try:
            amount = Decimal(amount_text)
            if not amount.is_finite():
                reasons.append(f"non-numeric amount {amount_text!r}")
            elif amount < 0:
                reasons.append(f"negative amount {amount_text}")
        except InvalidOperation:
            reasons.append(f"non-numeric amount {amount_text!r}")

    status = _clean(row.get("status"))
    if status not in valid_statuses:
        reasons.append(f"invalid status {status!r}" if status else "missing status")

    ts_text = _clean(row.get("timestamp"))
    if not ts_text:
        reasons.append("missing timestamp")
    else:
        try:
            _parse_timestamp(ts_text)
        except ValueError:
            reasons.append(f"invalid timestamp {ts_text!r}")

    return reasons


def find_duplicate_tx_ids(rows) -> dict[str, list[int]]:
    """
    Find duplicated transaction IDs.

    Returns each duplicated tx_id and every CSV line
    on which it appears.
    """

    occurrences: dict[str, list[int]] = defaultdict(list)

    for line_number, row in rows:
        tx_id = _clean(row.get("tx_id"))

        if tx_id:
            occurrences[tx_id].append(line_number)

    return {
        tx_id: line_numbers
        for tx_id, line_numbers in occurrences.items()
        if len(line_numbers) > 1
    }


def to_transactions(row):
    """Convert validated rows into a clean, typed record"""
    return {
        "txn_id": row.get("tx_id").strip(),
        "wallet_id": row.get("wallet_id").strip(),
        "type": row.get("type").strip(),
        "asset": row.get("asset").strip(),
        "amount": row.get("amount").strip(),
        "timestamp": row.get("timestamp").strip(),
        "status": row.get("status").strip(),
    }


# ========== Pipeline ================
def process_rows(rows):
    """Validate every row. Returns (valid_transactions, errors, total_rows)"""
    valid, errors = [], []
    rows_list = list(rows)
    duplicates = find_duplicate_tx_ids(rows_list)
    seen_ids = set()
    total = 0

    for line_no, row in rows:
        total += 1

        try:
            reasons = validate_row(row)

            tx_id = _clean(row.get("tx_id"))
            if tx_id and tx_id in seen_ids:
                reasons.append(f"duplicate tx_id: {tx_id}")

            if reasons:
                errors.append(
                    {"line": line_no, "row": dict(row), "reasons": ";".join(reasons)}
                )
            else:
                seen_ids.add(tx_id)
                valid.append(to_transactions(row))
        except Exception as error:
            errors.append(
                {
                    "line": line_no,
                    "row": dict(row),
                    "reasons": [f"could not process row: {error}"],
                }
            )

    return valid, errors, total, duplicates


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else transaction_path

    try:
        valid, errors, total, duplicates = process_rows(read_rows(path))
    except FileNotFoundError:
        print(f"file not found: {path}")
        sys.exit(1)
    except ValueError as exc:
        print(f"Couldn't load file: {exc}")
        sys.exit(1)

    print(f"Total rows read: {total}")
    print(f"Valid transaction count: {len(valid)}")
    print(f"Invalid transaction count: {len(errors)}")
    print(f"Number of duplicate rows: {len(duplicates)}")

    if errors:
        print("\n Error details: ")
    for err in errors:
        print(f"Line {err['line']}: row={err['row']!r};")
        print(f" reason={(err['reasons'])}")


if __name__ == "__main__":
    main()

# Duplicate detection should be treated as a data quality check. A duplicated transaction ID can lead
#  to double-counting if the data is processed without deduplication.

clean_records, rejected_records, total = process_rows(
    read_rows("data/transactions.csv")
)
print(clean_records)
print(rejected_records)
