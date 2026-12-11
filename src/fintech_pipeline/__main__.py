import argparse
import sys
from pathlib import Path

from .pipeline import run_pipeline


def main():
    parser = argparse.ArgumentParser(
        description="Validate and organise fintech transactions."
    )
    parser.add_argument(
        "--input",
        default="data/transactions.csv",
        help="Path to the input transactions CSV.",
    )
    parser.add_argument(
        "--output-dir", default="output", help="Directory for the generated CSV files."
    )

    args = parser.parse_args()

    input_path = Path(args.input)

    if not input_path.is_file():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    try:
        summary = run_pipeline(input_path, args.output_dir)
    except FileNotFoundError as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

    print("\n Pipeline completed successfully")
    print("-" * 30)
    for key, value in summary.items():
        print(f"{key.capitalize()}: {value}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
