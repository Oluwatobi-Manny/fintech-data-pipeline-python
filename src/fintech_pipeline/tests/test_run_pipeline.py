import pandas as pd

from fintech_pipeline.pipeline import run_pipeline


def test_run_pipelines_create_three_files_and_correct_counts(tmp_path):
    input_path = tmp_path / "transactions.csv"
    output_dir = tmp_path / "output"

    sample_data = [
        {
            "tx_id": "TX001",
            "wallet_id": "W001",
            "type": "deposit",
            "asset": "NGN",
            "amount": "1000.00",
            "timestamp": "2026-12-01 09:00:00",
            "status": "completed",
        },
        {
            "tx_id": "TX002",
            "wallet_id": "",
            "type": "withdrawal",
            "asset": "NGN",
            "amount": "500.00",
            "timestamp": "2026-12-01 10:00:00",
            "status": "completed",
        },
        {
            "tx_id": "TX003",
            "wallet_id": "W003",
            "type": "deposit",
            "asset": "USDT",
            "amount": "10.000000",
            "timestamp": "2026-12-01 11:00:00",
            "status": "completed",
        },
        {
            "tx_id": "TX003",
            "wallet_id": "W004",
            "type": "deposit",
            "asset": "USDT",
            "amount": "20.000000",
            "timestamp": "2026-12-01 12:00:00",
            "status": "completed",
        },
        {
            "tx_id": "TX005",
            "wallet_id": "W005",
            "type": "deposit",
            "asset": "NGN",
            "amount": "-50.00",
            "timestamp": "2026-12-01 13:00:00",
            "status": "completed",
        },
    ]

    pd.DataFrame(sample_data).to_csv(input_path, index=False)

    summary = run_pipeline(input_path, output_dir)

    clean_path = output_dir / "transactions_clean.csv"
    rejected_path = output_dir / "transactions_rejected.csv"
    duplicates_path = output_dir / "transactions_duplicates.csv"

    assert clean_path.is_file()
    assert rejected_path.is_file()
    assert duplicates_path.is_file()

    assert summary == {"total": 5, "clean": 1, "rejected": 2, "duplicates": 2}

    clean_df = pd.read_csv(clean_path, dtype=str)
    rejected_df = pd.read_csv(rejected_path, dtype=str)
    duplicates_df = pd.read_csv(duplicates_path, dtype=str)

    assert clean_df["tx_id"].tolist() == ["TX001"]
    assert len(rejected_df) == 2
    assert "error" in rejected_df.columns
    assert duplicates_df["tx_id"].tolist() == ["TX003", "TX003"]
    assert rejected_df["tx_id"].tolist() == ["TX002", "TX005"]
