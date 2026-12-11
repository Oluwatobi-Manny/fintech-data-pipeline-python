from decimal import Decimal, InvalidOperation


# Custom Exception
class InvalidTransactionError(Exception):
    """Raised when a transaction fails validation"""


# Parse_amount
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


# Validate transaction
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
