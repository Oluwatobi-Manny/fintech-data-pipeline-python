import argparse
import csv
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

ASSET_DECIMALS = {
    "NGN": 2,
    "USDT": 6,
    "BTC": 8,
}

ASSETS = list(ASSET_DECIMALS)
TRANSACTION_TYPES = ["deposit", "withdrawal", "trade", "transfer"]
STATUSES = ["completed", "completed", "completed", "pending", "failed"]

FIELDS = [
    "tx_id",
    "wallet_id",
    "type",
    "asset",
    "amount",
    "timestamp",
    "status",
]

START_DATE = datetime(2026, 11, 1, tzinfo=UTC)


def generate_amount(asset: str, rng: random.Random) -> str:
    """Generate a positive amount using the asset's decimal precision."""
    decimals = ASSET_DECIMALS[asset]

    # Occasionally generate larger amounts for transaction monitoring.
    if asset == "NGN":
        minor_units = rng.randint(100, 1_000_000_000)
    elif asset == "USDT":
        minor_units = rng.randint(100, 10_000_000_000)
    else:
        minor_units = rng.randint(1, 20_000_000)

    amount = Decimal(minor_units).scaleb(-decimals)
    return f"{amount:.{decimals}f}"


def generate_transaction(
    index: int,
    rng: random.Random,
) -> dict[str, str]:
    """Generate one synthetic transaction."""
    asset = rng.choice(ASSETS)
    timestamp = START_DATE + timedelta(seconds=rng.randint(0, 30 * 24 * 60 * 60))

    return {
        "tx_id": f"TX{100000 + index}",
        "wallet_id": f"W{rng.randint(1, 100):03d}",
        "type": rng.choice(TRANSACTION_TYPES),
        "asset": asset,
        "amount": generate_amount(asset, rng),
        "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
        "status": rng.choice(STATUSES),
    }


def generate_dataset(
    rows: int,
    seed: int,
    include_quality_issues: bool = True,
) -> list[dict[str, str]]:
    """Generate a reproducible transaction dataset."""
    if rows < 1:
        raise ValueError("rows must be greater than zero")

    rng = random.Random(seed)
    transactions = []

    for index in range(1, rows + 1):
        # Occasionally repeat an earlier transaction exactly.
        if include_quality_issues and transactions and rng.random() < 0.015:
            transactions.append(rng.choice(transactions).copy())
            continue

        transaction = generate_transaction(index, rng)

        if include_quality_issues:
            issue = rng.random()

            if issue < 0.005:
                transaction["amount"] = ""
            elif issue < 0.010:
                transaction["amount"] = f"-{transaction['amount']}"

        transactions.append(transaction)

    return transactions


def save_dataset(
    transactions: list[dict[str, str]],
    output_path: Path,
) -> None:
    """Save generated transactions as a CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(transactions)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate seeded synthetic fintech transactions."
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=1000,
        help="Number of transactions to generate (default: 1000).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed (default: 42).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/synthetic_transactions.csv"),
        help="Output CSV path.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Generate data without intentional quality issues.",
    )

    args = parser.parse_args()

    transactions = generate_dataset(
        rows=args.rows,
        seed=args.seed,
        include_quality_issues=not args.clean,
    )

    save_dataset(transactions, args.output)

    print(f"Generated {len(transactions)} transactions.")
    print(f"Seed: {args.seed}")
    print(f"Output: {args.output.resolve()}")


if __name__ == "__main__":
    main()
