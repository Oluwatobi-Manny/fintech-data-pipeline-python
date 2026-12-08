"""
DAY 3: WORKING WITH CSV AND JSON FILES

PROJECT: fintech-data-pipeline-python

ASSUMPTIONS:
- Use the Python standard library only.
- The source file is data/transactions.csv.
- The CSV contains a header row.
- Use csv.DictReader to read CSV files.
- Use csv.DictWriter to write CSV files.
- Use the json module to read and write JSON files.
- JSON output must use indent=2 for readability.
- Preserve transaction values as strings when reading and writing files.
- Only transactions with status == "completed" should be saved to completed_transactions.csv.
- The output directory is named output/.
- Create the output directory before saving files if it does not exist.
- Use the same records loaded from the source CSV throughout the exercise.
- The number of records loaded from the JSON file should match the original CSV record count.
- Handle missing files using FileNotFoundError.
- Keep function definitions at the top level.
- Put function calls and execution logic inside main().
- Use if __name__ == "__main__": to prevent execution when imported.
"""

import csv
import json
from pathlib import Path


# 1. LOAD DATA FROM A CSV FILE
def load_csv(path):
    """Return a list of dictionaries from a CSV file"""
    with open(path, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


# The csv.DictReader maps each row of a CSV file into a dictionary instead of a list
# of strings using the file header row as the keys. csv.reader requires to access
# columns by numeric index. csv.DictReader allows access values by column name.

# It is useful to have each row as a dictionary because it decouples the code from the
# physical layout of the CSV file and makes data manipulation easier.


# 2. SAVE THE TRANSACTIONS AS JSON
def save_json(records: list[dict] | dict, path: str | Path) -> None:
    """Save transactions as JSON"""
    with open(path, mode="w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)


# JSON is useful for storing structured data because it is lightweight,
# human readable and maps directly to native data structures.
# The indent = 2 formats the JSON output with line breaks and 2 spaces
# of indentation per nested level.
# json.dump writes JSON data directly to a file while json.dumps returns
# a python Str object in memory.


# 3. LOAD THE JSON FILE BACK INTO PYTHON
def load_json(path: str) -> list[dict]:
    """Loads json file"""
    with open(path, mode="r", encoding="utf-8") as file:
        return json.load(file)


# json.load returns a python list when a JSON file contains a list.
# It is important to verify data after saving and loading to ensure integrity
# to confirm that the information was not lost, corrupted or silently altered.


# 4. SAVE COMPLETED TRANSACTIONS AS A NEW CSV FILE
def save_csv(records, path, fieldnames):
    """Save records to a CSV file including the header"""

    with open(path, mode="w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(records)


# 5. GROUP TRANSACTION BY WALLET
def group_by_wallet(transactions: list[dict]) -> dict:
    """Group transactions by wallet_id"""

    wallets = {}

    for transaction in transactions:
        wallet_id = transaction.get("wallet_id")

        if wallet_id not in wallets:
            wallets[wallet_id] = []

        wallets[wallet_id].append(transaction)

    return wallets


# MAIN
def main():
    # Define paths
    input_path = Path("data/transactions.csv")
    output_dir = Path("output")

    csv_output_path = output_dir / "completed_transactions.csv"
    json_output_path = output_dir / "transactions.json"
    wallets_output_path = output_dir / "wallets.json"

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load transactions from CSV
    transactions = load_csv(input_path)

    print("Step 1: Load CSV")
    print(f"Records loaded: {len(transactions)}")

    # Save transactions as JSON
    save_json(transactions, str(json_output_path))

    print("\n Step 2: Save JSON")
    print(f"Transactions saved to {json_output_path}")

    # Load JSON and compare records
    json_transactions = load_json(str(json_output_path))
    original_count = len(transactions)
    json_count = len(json_transactions)

    print("\n Step 3: Load JSON")
    print(f"Original record count: {original_count}")
    print(f"JSON record count: {json_count}")
    print(f"Record counts match: {original_count == json_count}")
    print(f"Records are identical: {transactions == json_transactions}")

    # Filter and save completed transactions
    completed_transactions = [
        transaction
        for transaction in transactions
        if transaction["status"] == "completed"
    ]

    # Column names from initial transactions
    fieldnames = (
        list(transactions[0].keys())
        if transactions
        else ["tx_id", "wallet_id", "type", "asset", "amount", "timestamp", "status"]
    )

    save_csv(completed_transactions, csv_output_path, fieldnames)

    print("\n Step 4: Save completed transactions")
    print(f"Completed transactions saved: {len(completed_transactions)}")
    print(f"File saved to {csv_output_path}")

    # Handle missing files
    print("\n Step 5: Handle missing files")

    try:
        load_csv("data/missing_transactions.csv")
    except FileNotFoundError:
        print("The requested file could not be found. Please check the file path")

    # Group transactions by wallet
    wallets = group_by_wallet(transactions)
    save_json(wallets, wallets_output_path)

    print("\n Group By Wallet")
    print(f"Number of wallets: {len(wallets)}")
    print(f"Wallet data saved to: {wallets_output_path}")


if __name__ == "__main__":
    main()

"""
CSV and JSON are common data exchange formats in data engineering.

CSV is useful for tabular data where records share the same columns. JSON is
useful when data contains nested structures, such as wallets containing lists
of transactions.

These skills form part of a basic ETL workflow:
  Extract: Read transactions from CSV.
  Transform: Filter completed transactions or group by wallet.
  Load: Save the processed data as CSV or JSON.

This is a small version of the file-based data pipelines I will build as
I progress.
"""
