from pathlib import Path

import pandas as pd


# Load CSV
def load_csv(path: Path) -> pd.DataFrame:
    """Load csv while preserving its datatype"""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


# Save csv
def save_csv(df: pd.DataFrame, path: Path):
    """Create output path and save dataframe"""
    output_path = Path(path)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(output_path, index=False)
