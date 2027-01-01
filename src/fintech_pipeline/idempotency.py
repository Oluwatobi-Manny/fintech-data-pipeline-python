import csv
import json
from pathlib import Path

from fintech_pipeline.ledger import build_entries


def load_processed_ids(path):
    path = Path(path)
    if not path.exists():
        return set()
    return set(json.loads(path.read_text()))


def save_processed_ids(path, ids):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(ids), indent=2))


def filter_new(transactions, processed_ids):
    seen = set(processed_ids)
    new, skipped = [], []

    for tx in transactions:
        if tx["tx_id"] in seen:
            skipped.append(tx)
        else:
            seen.add(tx["tx_id"])
            new.append(tx)

    return new, skipped


def process_batch(transactions, state_path):
    processed_ids = load_processed_ids(state_path)
    new, skipped = filter_new(transactions, processed_ids)

    for tx in new:
        build_entries(tx)

    save_processed_ids(state_path, processed_ids | {tx["tx_id"] for tx in new})
    return {"new": len(new), "skipped": len(skipped)}


def main():
    with open("output/transactions_clean.csv", newline="") as f:
        transactions = list(csv.DictReader(f))
    result = process_batch(transactions, "output/processed_ids.json")
    print(result)


if __name__ == "__main__":
    main()
