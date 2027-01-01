import csv
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from decimal import InvalidOperation
from pathlib import Path

from fintech_pipeline.file_io import load_csv
from fintech_pipeline.money import ASSET_DECIMALS, from_minor_units, to_minor_units

ROOT_DIR = Path(__file__).resolve().parents[2]

LARGE_TRANSACTION = "large_transaction"
FREQUENT_WITHDRAWALS = "frequent_withdrawals"
FREQUENT_INITIATED_DEPOSITS = "frequent_initiated_deposits"
RULES = (LARGE_TRANSACTION, FREQUENT_WITHDRAWALS, FREQUENT_INITIATED_DEPOSITS)

LARGE_TX_THRESHOLD_MINOR = {
    "NGN": to_minor_units("5000000.00", ASSET_DECIMALS["NGN"]),
    "USDT": to_minor_units("3000.000000", ASSET_DECIMALS["USDT"]),
    "BTC": to_minor_units("0.10000000", ASSET_DECIMALS["BTC"]),
}

FLAG_FIELDS = ["rule", "wallet_id", "tx_id", "reason"]


@dataclass(frozen=True)
class Flag:
    rule: str
    wallet_id: str
    tx_id: str
    reason: str


def _amount_minor(row, asset):
    try:
        return to_minor_units(row["amount"], ASSET_DECIMALS[asset])
    except InvalidOperation:
        raise ValueError(
            f"Invalid amount for {row['tx_id']}: {row['amount']!r}"
        ) from None


def _day(row):
    timestamp = row.get("timestamp") or ""
    day = timestamp[:10]
    try:
        date.fromisoformat(day)
    except ValueError:
        raise ValueError(
            f"Invalid timestamp for {row['tx_id']}: {timestamp!r}"
        ) from None
    return day


def flag_large_transactions(rows):
    """Flag completed deposits and withdrawals at or above asset thresholds."""
    flags = []

    for row in rows:
        status = str(row["status"]).strip().lower()
        tx_type = str(row["type"]).strip().lower()

        if status != "completed":
            continue
        if tx_type not in {"deposit", "withdrawal"}:
            continue

        asset = str(row["asset"]).strip()

        if asset not in LARGE_TX_THRESHOLD_MINOR:
            raise ValueError(f"Unsupported asset for large transaction rule: {asset}")

        threshold = LARGE_TX_THRESHOLD_MINOR[asset]

        if _amount_minor(row, asset) >= threshold:
            shown = from_minor_units(threshold, ASSET_DECIMALS[asset])
            flags.append(
                Flag(
                    rule=LARGE_TRANSACTION,
                    wallet_id=row["wallet_id"],
                    tx_id=row["tx_id"],
                    reason=(
                        f"{row['type']} of {row['amount']} {asset} is at or above "
                        f" the {shown} {asset} threshold"
                    ),
                )
            )
    return flags


def _flag_busy_days(rows, *, tx_type, statuses, max_per_day, rule, label):
    """Helper function to flag frequent deposits and withdrawals."""
    counts = Counter()

    for row in rows:
        status = str(row["status"]).strip().lower()
        tx_type = str(row["type"]).strip().lower()

        if row["type"] == tx_type and (statuses is None or status in statuses):
            counts[(row["wallet_id"], _day(row))] += 1

    return [
        Flag(
            rule=rule,
            wallet_id=wallet_id,
            tx_id="",
            reason=f"{count} {label} on {day} (limit is {max_per_day} per day)",
        )
        for (wallet_id, day), count in sorted(counts.items())
        if count > max_per_day
    ]


def flag_frequent_withdrawals(rows, max_per_day=3):
    """Flag frequent withdrawals above max_per_day."""
    return _flag_busy_days(
        rows,
        tx_type="withdrawal",
        statuses={"completed"},
        max_per_day=max_per_day,
        rule=FREQUENT_WITHDRAWALS,
        label="withdrawals",
    )


def flag_frequent_initiated_deposits(rows, max_per_day=5, statuses=None):
    """Flag frequent deposits at or above max_per_day."""
    return _flag_busy_days(
        rows,
        tx_type="deposit",
        statuses=statuses,
        max_per_day=max_per_day,
        rule=FREQUENT_INITIATED_DEPOSITS,
        label="deposits initiated",
    )


def run_rules(rows):
    """Run all transaction monitoring rules and return results"""
    flags = (
        flag_large_transactions(rows)
        + flag_frequent_withdrawals(rows)
        + flag_frequent_initiated_deposits(rows)
    )

    return sorted(flags, key=lambda flag: (flag.wallet_id, flag.rule, flag.tx_id))


def write_flags(path, flags):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FLAG_FIELDS)
        writer.writeheader()
        writer.writerows(asdict(flag) for flag in flags)


def main():
    input_path = ROOT_DIR / "output" / "transactions_clean.csv"
    output_path = ROOT_DIR / "output" / "flags.csv"

    try:
        dataframe = load_csv(input_path)
        rows = dataframe.to_dict(orient="records")

        flags = run_rules(rows)

        write_flags(output_path, flags)

    except FileNotFoundError as error:
        print(f"Required file not found: {error}", file=sys.stderr)
        return 1

    except (ValueError, KeyError, TypeError) as error:
        print(f"Could not run transaction rule: {error}", file=sys.stderr)
        return 1

    except OSError as error:
        print(f"Could not save flags: {error}", file=sys.stderr)
        return 1

    print(f"Total Flags: {len(flags)}")

    rule_counts = defaultdict(int)
    for flag in flags:
        rule_counts[flag.rule] += 1

    for rule in sorted(rule_counts):
        print(f"{rule}: {rule_counts[rule]}")

    print(f"Flags saved to: {output_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
