import pandas as pd

from fintech_pipeline.file_io import load_csv, save_csv


def test_load_csv_reads_file_as_strings(tmp_path):
    csv_path = tmp_path / "transactions.csv"

    csv_path.write_text(
        "tx_id,wallet_id,amount\nTX001,W001,1000.50\nTX002,W002,250.00\n",
        encoding="utf-8",
    )

    df = load_csv(csv_path)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert df.columns.tolist() == ["tx_id", "wallet_id", "amount"]
    assert df.loc[0, "tx_id"] == "TX001"
    assert df.loc[0, "amount"] == "1000.50"
    assert pd.api.types.is_string_dtype(df["amount"])


def test_save_csv_creates_directory_and_saves_file(tmp_path):
    output_path = tmp_path / "output" / "transactions_clean.csv"

    df = pd.DataFrame(
        [
            {"tx_id": "TX001", "wallet_id": "W001", "amount": "1000.50"},
            {"tx_id": "TX002", "wallet_id": "W002", "amount": "250.00"},
        ]
    )

    save_csv(df, output_path)

    assert output_path.is_file()

    saved_df = pd.read_csv(output_path, dtype=str)

    assert len(saved_df) == 2
    assert saved_df.columns.tolist() == ["tx_id", "wallet_id", "amount"]
    assert saved_df.loc[0, "amount"] == "1000.50"


def test_save_csv_keeps_empty_dataframe_columns(tmp_path):
    output_path = tmp_path / "output" / "empty.csv"

    df = pd.DataFrame(columns=["tx_id", "wallet_id", "amount"])
    save_csv(df, output_path)

    assert output_path.is_file()

    saved_df = pd.read_csv(output_path, dtype=str)

    assert saved_df.empty
    assert saved_df.columns.tolist() == ["tx_id", "wallet_id", "amount"]
