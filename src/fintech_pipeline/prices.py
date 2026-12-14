import argparse
import json
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests

COINBASE_API_URL = "https://api.coinbase.com/v2/prices/{base}-{currency}/spot"


class PriceFetchError(Exception):
    """Raise am error when a currency cannot be fetched"""

    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


def fetch_spot_price(base: str, currency: str) -> Decimal:
    """Fetch a spot price from Coinbase and return it as Decimal"""
    url = COINBASE_API_URL.format(base=base.upper(), currency=currency.upper())

    try:
        response = requests.get(url, timeout=10)

    except requests.exceptions.Timeout as error:
        raise PriceFetchError(
            f"Request timed out while fetching {base}-{currency}.", retryable=True
        ) from error

    except requests.exceptions.ConnectionError as error:
        reason = error.args[0] if error.args else error
        raise PriceFetchError(
            f"Connection failed while fetching {base}-{currency}: {type(reason).__name__}",
            retryable=True,
        ) from error

    try:
        response.raise_for_status()
    except requests.exceptions.HTTPError as error:
        status_code = response.status_code
        retryable = status_code == 429 or 500 <= status_code <= 599

        raise PriceFetchError(
            f"Coinbase returned HTTP {status_code} for {base}-{currency}.",
            retryable=retryable,
        ) from error

    try:
        data = response.json()
        amount = data["data"]["amount"]
        price = Decimal(amount)

        if not price.is_finite() or price <= 0:
            raise ValueError("Price must be a positive finite number.")

        return price

    except (ValueError, KeyError, TypeError, InvalidOperation) as error:
        raise PriceFetchError(
            f"Coinbase returned an invalid price response for {base}-{currency}."
        ) from error


def fetch_with_retry(base: str, currency: str, max_retries: int = 3) -> Decimal:
    """Retry failures using exponential backoff."""

    for attempt in range(max_retries + 1):
        try:
            return fetch_spot_price(base, currency)
        except PriceFetchError as error:
            if not error.retryable or attempt == max_retries:
                raise
            delay = 2 ** attempt
            print(
                f"{error} Retrying in {delay} seconds "
                f"(retry {attempt + 1}/{max_retries})..."
            )
            time.sleep(delay)
    raise PriceFetchError("Price fetch failed unexpectedly.")


def save_prices(prices: dict, output_path: Path) -> None:
    """Save fetched prices and UTC timestamp as JSON"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    result = {
        "fetched_at": datetime.now(tz=UTC).isoformat(),
        "prices": {pair: str(price) for pair, price in prices.items()},
    }

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=2)

def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch crypto spot prices.")
    parser.add_argument(
        "symbols",
        nargs="*",
        default=["BTC", "ETH"],
        help="coins to fetch, e.g. BTC ETH SOL (default: BTC ETH)",
    )
    parser.add_argument(
        "--currency", default="USD", help="quote currency (default: USD)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output/prices.json"),
        help="where to save the JSON (default: output/prices.json)",
    )
    args = parser.parse_args(argv)

    # Normalise and drop duplicates while keeping order
    args.symbols = list(dict.fromkeys(s.upper() for s in args.symbols))
    args.currency = args.currency.upper()

    for code in [*args.symbols, args.currency]:
        if not code.isalnum():
            parser.error(f"Invalid symbol: {code!r}")

    return args


def fetch_prices(symbols: list, currency: str):
    """Fetch pair. Return prices, errors."""
    prices, errors = {}, {}

    for symbol in symbols:
        pair = f"{symbol}-{currency}"
        try:
            prices[pair] = fetch_with_retry(symbol, currency)
        except PriceFetchError as error:
            errors[pair] = str(error)

    return prices, errors


def main(argv=None):
    args = parse_args(argv)
    prices, errors = fetch_prices(args.symbols, args.currency)

    for pair, price in prices.items():
        print(f"{pair}: {price}")

    for pair, message in errors.items():
        print(f"{pair} failed: {message}", file=sys.stderr)

    if not prices:
        print("No prices fetched, nothing saved.", file=sys.stderr)
        return 1

    output_path = Path("output/prices.json")

    try:
        save_prices(prices, output_path)
    except OSError as error:
        print(f"Could not save prices to {output_path}: {error}", file=sys.stderr)
    print(f"\nPrices saved to {output_path}")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
