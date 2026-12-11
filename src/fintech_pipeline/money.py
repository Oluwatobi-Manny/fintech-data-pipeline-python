"""Make to_minor_units and from_minor_units reusable"""

from decimal import Decimal

ASSET_DECIMALS = {"NGN": 2, "USDT": 6, "BTC": 8}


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
