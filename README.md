# Fintech Data Pipeline Python

[![CI](https://github.com/Oluwatobi-Manny/fintech-data-pipeline-python/actions/workflows/ci.yml/badge.svg)](https://github.com/Oluwatobi-Manny/fintech-data-pipeline-python/actions/workflows/ci.yml)

## How to run

### 1. Activate the virtual environment

From the project root:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the transaction pipeline

From the `src/` directory:

```bash
cd src

python -m fintech_pipeline \
    --input ../data/transactions.csv \
    --output-dir ../output
```

You can also use the defaults if your working directory and file locations match the configured paths:

```bash
python -m fintech_pipeline
```

### 4. Run the tests

Return to the project root:

```bash
cd ..
pytest -v
```

### Generated files

The pipeline creates these files in the output directory:

- `transactions_clean.csv`: valid transactions with unique transaction IDs.
- `transactions_rejected.csv`: invalid transactions, including an `error` column explaining why each row was rejected.
- `transactions_duplicates.csv`: all valid rows belonging to duplicated transaction IDs.
