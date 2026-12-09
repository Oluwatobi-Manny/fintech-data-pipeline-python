"""
DAY 5: AUTOMATED TESTING WITH PYTEST

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use Python 3.12 or newer.
- Use pytest as the testing framework.
- The functions being tested are defined in src/day_04.py.
- Import functions directly from day_04 in the test file.
- Use Decimal for all financial amount comparisons. Never use float.
- Each test function must start with the prefix test_.
- Tests should be independent and must not depend on the order in which pytest executes them.
- Use assert to verify expected results.
- Use pytest.raises() to verify that expected exceptions are raised.
- Use pytest.mark.parametrize() to test multiple invalid inputs with one test function.
- A valid transaction must contain nonblank tx_id, wallet_id and status, and a valid, non-negative, finite amount.
- check_transaction() should return None when validation succeeds.
- check_transaction() should raise InvalidTransactionError when validation fails.
- validate_transactions() should return two lists: valid rows and invalid rows.
- Do not modify production code simply to make a test pass.
- Keep production code in src/ and test code in tests/.
- Run tests from the project root using: pytest -v.
- Temporarily introduce a bug in parse_amount() to confirm that the relevant test detects it, then restore the original implementation.
"""

from decimal import Decimal

import pytest

from day_04 import (
    InvalidTransactionError,
    check_transaction,
    count_errors,
    parse_amount,
    validate_transactions,
)


# Test parse_amount
def test_parse_amount_returns_decimal():
    result = parse_amount("100.50")

    assert result == Decimal("100.50")
    assert isinstance(result, Decimal)


def test_parse_amount_not_negative():
    with pytest.raises(ValueError):
        parse_amount("-5")


def test_parse_amount_blank_amount():
    with pytest.raises(ValueError):
        parse_amount(" ")


def test_parse_amount_not_non_numeric_text():
    with pytest.raises(ValueError):
        parse_amount("abc")


def test_parse_amount_returns_accurate_addition():
    result = parse_amount("0.1") + parse_amount("0.2")

    assert result == Decimal("0.3")


# Test check_transaction
def test_check_transaction_accepts_valid_transaction():
    row = {
        "tx_id": "tx_001",
        "wallet_id": "w_01",
        "type": "deposit",
        "asset": "NGN",
        "amount": "1000.00",
        "timestamp": "2026-12-01 10:00:00",
        "status": "completed",
    }

    assert check_transaction(row) is None


def test_check_transaction_rejects_invalid_transaction():
    blank_tx_id = {
        "tx_id": " ",
        "wallet_id": "w_02",
        "type": "deposit",
        "asset": "USD",
        "amount": "10.00",
        "timestamp": "2026-12-10 12:53:30",
        "status": "completed",
    }

    blank_wallet_id = {
        "tx_id": "tx_002",
        "wallet_id": " ",
        "type": "trade",
        "asset": "BTC",
        "amount": "0.0002",
        "timestamp": "2026-11-10 01:23:00",
        "status": "completed",
    }

    blank_status = {
        "tx_id": "tx_003",
        "wallet_id": "w_03",
        "type": "deposit",
        "asset": "NGN",
        "amount": "1000.00",
        "timestamp": "2026-12-01 10:00:00",
        "status": " ",
    }

    with pytest.raises(InvalidTransactionError):
        check_transaction(blank_wallet_id)
    with pytest.raises(InvalidTransactionError):
        check_transaction(blank_tx_id)
    with pytest.raises(InvalidTransactionError):
        check_transaction(blank_status)


# Parametrize tests
@pytest.mark.parametrize("amount", ["", " ", "abc", "-5", "NaN", "Infinity"])
def test_parse_amount_rejects_invalid_numbers(amount):
    with pytest.raises(ValueError):
        parse_amount(amount)


# Test validate_transactions
def test_validate_transactions_separates_valid_and_invalid_transactions():
    rows = [
        {
            "tx_id": "tx_001",
            "wallet_id": "w_01",
            "type": "deposit",
            "asset": "NGN",
            "amount": "1000.00",
            "timestamp": "2026-12-01 10:00:00",
            "status": "completed",
        },
        {
            "tx_id": "tx_002",
            "wallet_id": "w_02",
            "type": "withdrawal",
            "asset": "NGN",
            "amount": "-500.00",
            "timestamp": "2026-12-01 11:00:00",
            "status": "completed",
        },
        {
            "tx_id": "tx_003",
            "wallet_id": "w_03",
            "type": "deposit",
            "asset": "NGN",
            "amount": "2500.00",
            "timestamp": "2026-12-01 12:00:00",
            "status": "pending",
        },
        {
            "tx_id": "",
            "wallet_id": "w_04",
            "type": "transfer",
            "asset": "NGN",
            "amount": "300.00",
            "timestamp": "2026-12-01 13:00:00",
            "status": "completed",
        },
    ]

    valid_rows, invalid_rows = validate_transactions(rows)

    assert len(valid_rows) == 2
    assert len(invalid_rows) == 2

    assert [record["line_number"] for record in invalid_rows] == [3, 5]


# Test count_errors
def test_count_errors_count_accurately():
    invalid_rows = [
        {"line_number": 2, "row": {}, "error": "blank amount"},
        {"line_number": 3, "row": {}, "error": "negative amount"},
        {"line_number": 4, "row": {}, "error": "blank amount"},
        {"line_number": 5, "row": {}, "error": "blank tx_id"},
    ]

    result = count_errors(invalid_rows)

    assert result == {"blank amount": 2, "negative amount": 1, "blank tx_id": 1}


"""
Automated testing helps ensure that changes to your data pipeline do not silently break existing
functionality. In production data engineering, tests help verify data transformations, validation rules,
file processing and pipeline behaviour before changes are deployed.
"""

