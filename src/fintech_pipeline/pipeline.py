import logging
import os
import tempfile
from pathlib import Path

import pandas as pd

from fintech_pipeline.file_io import load_csv, save_csv

from .validation import InvalidTransactionError, check_transaction

logger = logging.getLogger(__name__)


# Find invalid reasons
def find_invalid_reason(row: dict) -> str | None:
    try:
        check_transaction(row)
    except InvalidTransactionError as error:
        return str(error)
    return None


def row_to_raw_dict(row: pd.Series) -> dict:
    return {k: (None if pd.isna(v) else str(v)) for k, v in row.items()}


# Run pipeline

REQUIRED_COLUMNS = ("tx_id", "wallet_id", "amount")


class PipelineError(Exception):
    """Raised when the pipeline cannot complete."""


def _read_input(input_path: Path) -> pd.DataFrame:
    if not input_path.is_file():
        raise PipelineError(f"Input file not found: {input_path}")

    try:
        df = load_csv(input_path)
    except (
        OSError,
        UnicodeDecodeError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as exc:
        raise PipelineError(f"Could not read {input_path}: {exc}") from exc

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise PipelineError(f"Missing required columns: {', '.join(missing)}")

    return df


def _normalise(value):
    """Strip whitespace and turn blank or missing values into pd.NA."""
    if pd.isna(value):
        return pd.NA
    return str(value).strip() or pd.NA


def _clean_values(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    for column in REQUIRED_COLUMNS:
        cleaned[column] = cleaned[column].map(_normalise).astype("object")
    return cleaned


def _validate_row(row: pd.Series):
    """Return the rejection reason, or None if the row is valid."""
    try:
        return find_invalid_reason(row_to_raw_dict(row))
    except (ValueError, TypeError, ArithmeticError) as exc:
        logger.warning("Validation failed on row %s: %s", row.name, exc)
        return f"validation error: {exc}"


def _split_transactions(df: pd.DataFrame):
    """Return (clean, rejected, duplicates)."""
    # Built explicitly because df.apply() on an empty frame returns a DataFrame
    reasons = pd.Series(
        [_validate_row(row) for _, row in df.iterrows()],
        index=df.index,
        dtype="object",
    )
    invalid = reasons.notna()

    rejected = df[invalid].assign(error=reasons[invalid])
    valid = df[~invalid]

    # Every copy of a repeated tx_id is held back for review
    is_duplicate = valid.duplicated(subset="tx_id", keep=False)
    duplicates = valid[is_duplicate].sort_values("tx_id", kind="stable")
    clean = valid[~is_duplicate]

    return clean, rejected, duplicates


def _save_outputs(outputs: dict, output_dir: Path) -> None:
    """Write every file to a temp folder first, then move them into place."""
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output_dir) as tmp:
            for filename, frame in outputs.items():
                save_csv(frame, Path(tmp) / filename)
            for filename in outputs:
                os.replace(Path(tmp) / filename, output_dir / filename)
    except OSError as exc:
        raise PipelineError(f"Could not save to {output_dir}: {exc}") from exc


def run_pipeline(input_path, output_dir) -> dict:
    """Validate transactions, separate duplicates and save output files."""
    input_path = Path(input_path)
    output_dir = Path(output_dir)

    logger.info("Processing %s", input_path)
    df = _read_input(input_path)
    clean, rejected, duplicates = _split_transactions(_clean_values(df))

    _save_outputs(
        {
            "transactions_clean.csv": clean,
            "transactions_rejected.csv": rejected,
            "transactions_duplicates.csv": duplicates,
        },
        output_dir,
    )

    summary = {
        "total": len(df),
        "clean": len(clean),
        "rejected": len(rejected),
        "duplicates": len(duplicates),
    }
    logger.info("Done: %s", summary)
    return summary
