"""
DAY 6: INTRODUCTION TO PANDAS

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use Python 3.12 or newer.
- Use pandas for DataFrame operations.
- Install pandas using: pip install pandas.
- Add pandas to requirements.txt.
- Use the existing data/transactions.csv file.
- The CSV contains a header row.
- Treat transaction values as strings when initially loading the CSV.
- Do not convert monetary amounts to float.
- Blank cells may be represented as empty strings or NaN.
- Inspect how pandas represents missing values before cleaning.
- A valid record for this exercise must have nonblank tx_id, wallet_id and amount.
- Treat whitespace-only values as blank too.
- Duplicate detection should use tx_id.
- Use duplicated(subset="tx_id", keep=False) to identify every occurrence of a duplicated transaction ID.
- Do not automatically remove duplicate transaction IDs.
- Preserve the original DataFrame while creating a separate clean DataFrame.
- Completed deposits must have type == "deposit" and status == "completed".
- Count transactions by status and type using value_counts().
- Save the cleaned DataFrame to output/transactions_clean.csv.
- Create the output directory if it does not exist.
- Use index=False when saving the cleaned CSV.
- Keep function definitions and constants at the top level.
- Put all function calls and execution logic inside main().
- Use if __name__ == "__main__": to prevent execution when imported.
- For the bonus, group transactions by asset.
- For bonus monetary aggregation, use integer minor units rather than float.
- Use NGN = 2 decimal places, USDT = 6 decimal places, and BTC = 8 decimal places.
- Invalid or blank amounts should not be silently converted to zero.
"""

import logging
from pathlib import Path

import pandas as pd

from day_04 import InvalidTransactionError, check_transaction, parse_amount
from money import from_minor_units, to_minor_units

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# Load CSV
def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


# Find invalid reasons
def find_invalid_reason(row: dict) -> str | None:
    try:
        check_transaction(row)
    except InvalidTransactionError as error:
        return str(error)
    return None


def row_to_raw_dict(row: pd.Series) -> dict:
    return {k: (None if pd.isna(v) else str(v)) for k, v in row.items()}


# Clean transactions
def clean_transactions(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    required_columns = ["tx_id", "wallet_id", "amount"]

    cleaned_df = df.copy()

    # Convert whitespace and empty strings into NA
    for column in required_columns:
        blank_values = cleaned_df[column].str.strip().eq("")
        cleaned_df.loc[blank_values, column] = pd.NA

    # Isolate invalid rows first
    reasons = cleaned_df.apply(
        lambda row: find_invalid_reason(row_to_raw_dict(row)), axis=1
    )
    invalid_mask = reasons.notna()

    invalid_transactions = (
        cleaned_df[invalid_mask].assign(error=reasons[invalid_mask]).copy()
    )

    # Filter valid transactions
    non_invalid = cleaned_df[~invalid_mask].copy()

    # Keeping all duplicate transactions
    all_dup_mask = non_invalid.duplicated(subset="tx_id", keep=False)
    duplicated_transactions = non_invalid[all_dup_mask].sort_values(by="tx_id").copy()

    # Drop duplicates in valid_transactions
    valid_transactions = non_invalid.drop_duplicates(subset="tx_id", keep=False).copy()

    return valid_transactions, invalid_transactions, duplicated_transactions


# Group and aggregate by assets
def total_amount_by_asset(df: pd.DataFrame) -> dict:
    """Aggregate monetary totals for each asset"""

    asset_decimals = {"NGN": 2, "USDT": 6, "BTC": 8}

    totals = {}

    for row in df[["asset", "amount"]].itertuples(index=False):
        asset = row.asset
        amount = row.amount

        if asset not in asset_decimals:
            logger.warning("Unsupported asset: %s", asset)
            continue

        try:
            minor_units = to_minor_units(amount, asset_decimals[asset])
        except ValueError as error:
            logger.warning(
                "Skipping invalid amount %r for %s: %s", amount, asset, error
            )
            continue

        totals[asset] = totals.get(asset, 0) + minor_units

    return {
        asset: from_minor_units(total, asset_decimals[asset])
        for asset, total in totals.items()
    }


# MAIN
def main():
    input_path = Path("data/transactions.csv")
    output_dir = Path("output")
    output_path = output_dir / "transactions_clean.csv"
    required_columns = ["tx_id", "wallet_id", "amount"]

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load and Inspect
    print("Step 1: Load transactions")
    print("-" * 50)

    df = load_csv(input_path)

    print("\n DataFrame Shape:")
    print(df.shape)

    print("\n DataFrame Column names:")
    print(df.columns.tolist())

    print("\n DataFrame First 5 rows:")
    print(df.head())

    print("\n DataFrame Information:")
    df.info()

    print("\n DataFrame Missing Value:")
    print(df[required_columns].isna().sum())

    print("\n Empty or whitespace only values")
    for column in required_columns:
        blank_count = df[column].fillna("").str.strip().eq("").sum()
        print(f"{column}: {blank_count}")

    # Count by status and type
    print("-" * 50)
    print("\n Step 2: Transaction counts")
    print("-" * 50)

    print("\n Transactions by type: ")
    print(df["type"].value_counts(dropna=False))

    print("\n Transactions by status: ")
    print(df["status"].value_counts(dropna=False))

    # Filter completed deposits
    print("-" * 50)
    print("\n Step 3: Completed deposits")
    print("-" * 50)

    completed_deposits = df[(df["type"] == "deposit") & (df["status"] == "completed")]
    print(f"Completed deposits: {len(completed_deposits)}")
    print(completed_deposits.head())

    # Clean transactions
    print("-" * 50)
    print("\n Step 4: Clean transactions")
    print("-" * 50)

    rows_before = len(df)
    print(f"Rows before cleaning: {rows_before}")

    valid_transactions, invalid_transactions, duplicated_transactions = (
        clean_transactions(df)
    )

    print(valid_transactions.head())
    print(invalid_transactions.head())
    print(duplicated_transactions.head())

    rows_after = len(valid_transactions)
    print(f"Rows after cleaning: {rows_after}")

    rows_removed = rows_before - rows_after
    print(f"Rows removed: {rows_removed}")

    invalid_rows_count = len(invalid_transactions)
    print(f"Invalid_rows count: {invalid_rows_count}")

    # Count transactions by asset
    print("-" * 50)
    print("\n Step 5: Transactions by asset")
    print("-" * 50)

    asset_count = valid_transactions.groupby("asset").size()

    print(asset_count)

    # Total amount per asset
    print("-" * 50)
    print("\n Step 6: Total amount per asset")
    print("-" * 50)

    valid_deposits = valid_transactions[
        (valid_transactions["type"] == "deposit")
        & (valid_transactions["status"] == "completed")
    ]
    asset_totals = total_amount_by_asset(valid_deposits)

    for asset, total in asset_totals.items():
        print(f"{asset}: {total}")

    # Save clean data
    print("-" * 50)
    print("\n Step 7: Save clean transactions")
    print("-" * 50)

    valid_transactions.to_csv(output_path, index=False)
    print(f"Clean transactions saved to: {output_path}")


if __name__ == "__main__":
    main()
