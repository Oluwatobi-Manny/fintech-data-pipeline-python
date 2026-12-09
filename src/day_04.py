"""
DAY 4: DATA VALIDATION AND EXCEPTION HANDLING

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use Python 3.12 or newer.
- Use the existing data/transactions.csv file from previous exercises.
- The CSV contains a header row and transaction records.
- Transaction amounts are stored as strings.
- Use Decimal for all monetary amount parsing and calculations. Never use float.
- An amount is invalid if it is blank, cannot be converted to a Decimal, is negative, or is not a finite number.
- The required fields are tx_id, wallet_id and status.
- A required field is invalid if it is blank or contains only whitespace.
- Define InvalidTransactionError as a custom exception for invalid transactions.
- parse_amount() should raise ValueError when an amount is invalid.
- check_transaction() should call parse_amount() to validate the amount.
- A transaction is valid only if all required fields and its amount pass validation.
- Keep valid transactions in one list and invalid transactions in another.
- Each invalid record must retain its CSV line number, original row and error message.
- Count errors by their exact error message using a dictionary.
- Each invalid transaction should be counted once, using the first validation
    error encountered. Do not collect multiple errors from the same row.
- Print the total number of rows, valid rows, invalid rows, error counts and the first three invalid records.
- If the input CSV is missing, catch FileNotFoundError and display a friendly message.
- Never use a bare except: statement.
- Never use except ...: pass.
- Every caught error must be recorded or reported.
- Keep class and function definitions at the top level.
- Put all function calls and execution logic inside main().
"""

import csv
import logging
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# 1. Custom Exception
class InvalidTransactionError(Exception):
    """Raised when a transaction fails validation"""


# 2. Parse transaction amount
def parse_amount(text: str | None) -> Decimal:
    """Convert amount string to Decimal and validate it"""

    if text is None or not text.strip():
        raise ValueError("blank amount")

    try:
        amount = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError(f"amount not a valid number: {text!r}") from None

    if not amount.is_finite():
        raise ValueError(f"amount must be a finite number: {text!r}")

    if amount < 0:
        raise ValueError("negative amount")

    return amount


# 3. Validate transaction
def check_transaction(row: dict) -> None:
    """Validate required transaction fields and amount"""

    required_fields = ["tx_id", "wallet_id", "status"]

    for field in required_fields:
        value = row.get(field)

        if value is None or not value.strip():
            raise InvalidTransactionError(f"blank {field}")

    try:
        parse_amount(row.get("amount"))
    except ValueError as error:
        raise InvalidTransactionError(str(error)) from error


# 4. Load CSV
def load_csv(path) -> list[dict]:
    """Read CSV records into a list of dictionaries"""
    with open(path, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


# 5. Validate all transactions
def validate_transactions(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Validates transactions and separate into valid and invalid transactions"""

    valid_rows = []
    invalid_rows = []

    # CSV line 1 is the header so first record is line 2

    for line_number, row in enumerate(rows, start=2):
        try:
            check_transaction(row)
            valid_rows.append(row)
        except InvalidTransactionError as error:
            invalid_rows.append(
                {"line_number": line_number, "row": row, "error": str(error)}
            )

    return valid_rows, invalid_rows


# 6. Count errors by reason
def count_errors(invalid_rows: list[dict]) -> dict:
    """Count validation errors by reason"""

    error_counts = {}

    for record in invalid_rows:
        reason = record.get("error")

        if reason not in error_counts:
            error_counts[reason] = 0

        error_counts[reason] += 1

    return error_counts


# MAIN
def main():
    input_path = Path("data/transactions.csv")

    try:
        transactions = load_csv(input_path)
    except FileNotFoundError:
        logger.error("Input file not found: %s", input_path)
        sys.exit(1)

    valid_rows, invalid_rows = validate_transactions(transactions)

    error_counts = count_errors(invalid_rows)

    print("=" * 45)
    print("\nTransaction validation summary")
    print("=" * 45)

    print(f"Total rows: {len(transactions)}")
    print(f"Valid rows: {len(valid_rows)}")
    print(f"Invalid rows: {len(invalid_rows)}")

    print("=" * 45)
    print("\nError Counts")
    print("=" * 45)

    if error_counts:
        for reason, count in error_counts.items():
            print(f"{reason} : {count}")
    else:
        print("No validation errors found")

    print("=" * 45)
    print("\nFirst 3 valid transactions")
    print("=" * 45)

    print(valid_rows[:3])

    print("=" * 45)
    print("\nFirst 3 invalid transactions")
    print("=" * 45)

    for record in invalid_rows[:3]:
        print(f"Line Number: {record['line_number']}")
        print(f"Transaction: {record['row']}")
        print(f"Error: {record['error']}")

    logger.info(
        "Validation complete | Total: %s | Valid: %s | Invalid: %s",
        len(transactions),
        len(valid_rows),
        len(invalid_rows),
    )


if __name__ == "__main__":
    main()
"""
DAY 4: DATA VALIDATION AND EXCEPTION HANDLING

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use Python 3.12 or newer.
- Use the existing data/transactions.csv file from previous exercises.
- The CSV contains a header row and transaction records.
- Transaction amounts are stored as strings.
- Use Decimal for all monetary amount parsing and calculations. Never use float.
- An amount is invalid if it is blank, cannot be converted to a Decimal, is negative, or is not a finite number.
- The required fields are tx_id, wallet_id and status.
- A required field is invalid if it is blank or contains only whitespace.
- Define InvalidTransactionError as a custom exception for invalid transactions.
- parse_amount() should raise ValueError when an amount is invalid.
- check_transaction() should call parse_amount() to validate the amount.
- A transaction is valid only if all required fields and its amount pass validation.
- Keep valid transactions in one list and invalid transactions in another.
- Each invalid record must retain its CSV line number, original row and error message.
- Count errors by their exact error message using a dictionary.
- Each invalid transaction should be counted once, using the first validation
    error encountered. Do not collect multiple errors from the same row.
- Print the total number of rows, valid rows, invalid rows, error counts and the first three invalid records.
- If the input CSV is missing, catch FileNotFoundError and display a friendly message.
- Never use a bare except: statement.
- Never use except ...: pass.
- Every caught error must be recorded or reported.
- Keep class and function definitions at the top level.
- Put all function calls and execution logic inside main().
"""

import csv
import logging
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# 1. Custom Exception
class InvalidTransactionError(Exception):
    """Raised when a transaction fails validation"""


# 2. Parse transaction amount
def parse_amount(text: str | None) -> Decimal:
    """Convert amount string to Decimal and validate it"""

    if text is None or not text.strip():
        raise ValueError("blank amount")

    try:
        amount = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError(f"amount not a valid number: {text!r}") from None

    if not amount.is_finite():
        raise ValueError(f"amount must be a finite number: {text!r}")

    if amount < 0:
        raise ValueError("negative amount")

    return amount


# 3. Validate transaction
def check_transaction(row: dict) -> None:
    """Validate required transaction fields and amount"""

    required_fields = ["tx_id", "wallet_id", "status"]

    for field in required_fields:
        value = row.get(field)

        if value is None or not value.strip():
            raise InvalidTransactionError(f"blank {field}")

    try:
        parse_amount(row.get("amount"))
    except ValueError as error:
        raise InvalidTransactionError(str(error)) from error


# 4. Load CSV
def load_csv(path) -> list[dict]:
    """Read CSV records into a list of dictionaries"""
    with open(path, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


# 5. Validate all transactions
def validate_transactions(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Validates transactions and separate into valid and invalid transactions"""

    valid_rows = []
    invalid_rows = []

    # CSV line 1 is the header so first record is line 2

    for line_number, row in enumerate(rows, start=2):
        try:
            check_transaction(row)
            valid_rows.append(row)
        except InvalidTransactionError as error:
            invalid_rows.append(
                {"line_number": line_number, "row": row, "error": str(error)}
            )

    return valid_rows, invalid_rows


# 6. Count errors by reason
def count_errors(invalid_rows: list[dict]) -> dict:
    """Count validation errors by reason"""

    error_counts = {}

    for record in invalid_rows:
        reason = record.get("error")

        if reason not in error_counts:
            error_counts[reason] = 0

        error_counts[reason] += 1

    return error_counts


# MAIN
def main():
    input_path = Path("data/transactions.csv")

    try:
        transactions = load_csv(input_path)
    except FileNotFoundError:
        logger.error("Input file not found: %s", input_path)
        sys.exit(1)

    valid_rows, invalid_rows = validate_transactions(transactions)

    error_counts = count_errors(invalid_rows)

    print("=" * 45)
    print("\nTransaction validation summary")
    print("=" * 45)

    print(f"Total rows: {len(transactions)}")
    print(f"Valid rows: {len(valid_rows)}")
    print(f"Invalid rows: {len(invalid_rows)}")

    print("=" * 45)
    print("\nError Counts")
    print("=" * 45)

    if error_counts:
        for reason, count in error_counts.items():
            print(f"{reason} : {count}")
    else:
        print("No validation errors found")

    print("=" * 45)
    print("\nFirst 3 valid transactions")
    print("=" * 45)

    print(valid_rows[:3])

    print("=" * 45)
    print("\nFirst 3 invalid transactions")
    print("=" * 45)

    for record in invalid_rows[:3]:
        print(f"Line Number: {record['line_number']}")
        print(f"Transaction: {record['row']}")
        print(f"Error: {record['error']}")

    logger.info(
        "Validation complete | Total: %s | Valid: %s | Invalid: %s",
        len(transactions),
        len(valid_rows),
        len(invalid_rows),
    )


if __name__ == "__main__":
    main()
