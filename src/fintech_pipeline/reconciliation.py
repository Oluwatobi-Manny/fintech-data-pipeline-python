import csv
import json
import sys
from pathlib import Path

from fintech_pipeline.money import ASSET_DECIMALS, to_minor_units

ROOT_DIR = Path(__file__).resolve().parents[0]

"""We use sample of synthetic data for the internal transactions and provider transactions"""


def index_by_id(rows):
    indexed = {}

    for row in rows:
        if not isinstance(row, dict):
            raise TypeError(
                f"Expected transaction rows to be dictionaries, got {type(row).__name__}"
            )

        raw = row.get("tx_id")
        if raw is None or not str(raw).strip():
            raise ValueError("Transaction has a missing or blank tx_id")
        tx_id = str(raw).strip()

        if tx_id is None or not str(tx_id).strip():
            raise ValueError("Transaction has a missing or blank_id")

        if tx_id in indexed:
            raise ValueError(f"Duplicate tx_id: {tx_id}")

        indexed[tx_id] = row
    return indexed


def _minor(row, asset):
    return to_minor_units(row.get("amount"), ASSET_DECIMALS[asset])


def reconcile(internal, provider):
    internal_index = index_by_id(internal)
    provider_index = index_by_id(provider)

    internal_ids = set(internal_index)
    provider_ids = set(provider_index)

    common_ids = internal_ids & provider_ids
    matched = []
    mismatches = []

    missing_in_internal = sorted(provider_ids - internal_ids)
    missing_in_provider = sorted(internal_ids - provider_ids)

    for tx_id in sorted(common_ids):
        internal_row = internal_index[tx_id]
        provider_row = provider_index[tx_id]

        internal_asset = internal_row["asset"].strip().upper()
        provider_asset = provider_row["asset"].strip().upper()

        if internal_asset not in ASSET_DECIMALS:
            raise ValueError(
                f"Unsupported internal asset for {tx_id}: {internal_asset}"
            )

        if provider_asset not in ASSET_DECIMALS:
            raise ValueError(
                f"Unsupported provider asset for {tx_id}: {provider_asset}"
            )

        if internal_asset != provider_asset:
            raise ValueError(
                f"Asset mismatch for {tx_id}: "
                f"internal = {internal_asset}, provider = {provider_asset}"
            )

        if _minor(internal_row, internal_asset) == _minor(provider_row, provider_asset):
            matched.append(tx_id)
        else:
            mismatches.append(
                {
                    "tx_id": tx_id,
                    "internal_asset": internal_row["asset"],
                    "provider_asset": provider_row["asset"],
                    "internal_amount": internal_row["amount"],
                    "provider_amount": provider_row["amount"],
                }
            )
    return {
        "matched": matched,
        "missing_in_provider": missing_in_provider,
        "missing_in_internal": missing_in_internal,
        "mismatches": mismatches,
    }


def load_rows(path):
    with open(path, newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def has_issues(result):
    return bool(
        result["missing_in_provider"]
        or result["missing_in_internal"]
        or result["mismatches"]
    )


def main():
    """Load sample data, reconcile transactions and save the report"""
    internal_path = ROOT_DIR / "data" / "internal_sample.csv"
    provider_path = ROOT_DIR / "data" / "provider_sample.csv"
    output_path = ROOT_DIR / "output" / "reconciliation_report.json"

    try:
        internal = load_rows(internal_path)
        provider = load_rows(provider_path)

        report = reconcile(internal, provider)

    except FileNotFoundError as error:
        print(f"Input file not found: {error}", file=sys.stderr)
        return 1
    except (ValueError, KeyError, TypeError) as error:
        print(f"Reconciliation failed: {error}", file=sys.stderr)
        return 1

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", newline="", encoding="utf-8") as file:
            json.dump(report, file, indent=2)
    except OSError as error:
        print(f"Could not save reconciliation report: {error}", file=sys.stderr)
        return 1

    matched_count = len(report["matched"])
    missing_provider_count = len(report["missing_in_provider"])
    missing_internal_count = len(report["missing_in_internal"])
    mismatch_count = len(report["mismatches"])

    print(
        f"Reconciliation complete: {matched_count} matched, "
        f"{missing_provider_count} missing in provider, "
        f"{missing_internal_count} missing internally, "
        f"{mismatch_count} amount mismatches."
    )

    print(f"Report saved to: {output_path}")

    return 1 if has_issues(report) else 0


if __name__ == "__main__":
    sys.exit(main())
