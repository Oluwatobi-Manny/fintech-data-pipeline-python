from decimal import Decimal

import pytest

from fintech_pipeline.money import from_minor_units, to_minor_units
from fintech_pipeline.validation import (
    InvalidTransactionError,
    check_transaction,
    parse_amount,
)


# Test from_minor_units
@pytest.mark.parametrize(
    "minor, decimals, expected",
    [
        (1100, 2, "11.00"),
        (5, 4, "0.0005"),
        (0, 2, "0.00"),
        (500, 0, "500"),
    ],
)
def test_from_minor_units_valid(minor, decimals, expected):
    assert from_minor_units(minor, decimals) == expected


@pytest.mark.parametrize(
    "major, decimals, expected",
    [
        ("1000.22", 2, 100022),
        ("19.99", 2, 1999),  # Catches float multiplication bugs
        ("0.0005", 4, 5),
        ("0.00", 2, 0),
        ("500", 0, 500),
        ("-5000.00", 2, -500000),
    ],
)
def test_to_minor_units_valid(major, decimals, expected):
    assert to_minor_units(major, decimals) == expected


@pytest.mark.parametrize(
    "invalid_major, decimals",
    [
        ("10.123", 2),  # Too many decimal places
        ("", 2),  # Empty string
        ("abc", 2),  # Non-numeric string
    ],
)
def test_to_minor_units_invalid(invalid_major, decimals):
    with pytest.raises(ValueError):
        to_minor_units(invalid_major, decimals)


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
