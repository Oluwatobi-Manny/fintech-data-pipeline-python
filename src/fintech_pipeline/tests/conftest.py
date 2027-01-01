import os
from pathlib import Path

import psycopg
import pytest

PG_VARIABLES = ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD")

TEST_DATABASE = "fintech_test"

ROOT_DIR = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT_DIR / "sql" / "schema.sql"


@pytest.fixture
def conn():
    """Provide a test PostgreSQL database connection"""
    missing = [variable for variable in PG_VARIABLES if not os.environ.get(variable)]

    if missing:
        pytest.skip(f"PostgreSQL not configured (missing {', '.join(missing)})")

    database = os.environ["PGDATABASE"]

    if database != TEST_DATABASE:
        pytest.fail(
            f"Refusing to run: PGDATABASE is {database!r}. "
            f"Integration tests only run on {TEST_DATABASE!r}.",
            pytrace=False,
        )

    if not SCHEMA_PATH.is_file():
        pytest.fail(f"Database schema not found: {SCHEMA_PATH}")

    connection = None

    try:
        connection = psycopg.connect()
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        connection.execute(schema)
        connection.execute("TRUNCATE TABLE transactions")
        connection.commit()

        yield connection

    finally:
        if connection is not None:
            connection.close()
