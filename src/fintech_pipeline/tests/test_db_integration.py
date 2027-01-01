import csv
from datetime import UTC, datetime

import pytest

from fintech_pipeline.queries import (
    SQL_PATH,
    diff_balances,
    fetch_wallet_balances,
    get_ledger_balances,
)
from fintech_pipeline.sql.db import load_transactions

pytestmark = pytest.mark.integration


def make_tx(tx_id, wallet_id, amount, tx_type, status, asset, timestamp):
    return {
        "tx_id": tx_id,
        "wallet_id": wallet_id,
        "type": tx_type,
        "asset": asset,
        "amount": amount,
        "timestamp": timestamp,
        "status": status,
    }


rows = [
    make_tx(
        tx_id="TXTEST001",
        wallet_id="W001",
        tx_type="deposit",
        asset="NGN",
        amount="1000.50",
        timestamp="2026-11-02T09:14:22Z",
        status="completed",
    ),
    make_tx(
        tx_id="TXTEST002",
        wallet_id="W001",
        tx_type="withdrawal",
        asset="NGN",
        amount="100.00",
        timestamp="2026-11-02T10:14:22Z",
        status="completed",
    ),
    make_tx(
        tx_id="TXTEST003",
        wallet_id="W002",
        tx_type="deposit",
        asset="USDT",
        amount="50.000000",
        timestamp="2026-11-02T11:14:22Z",
        status="completed",
    ),
    make_tx(
        tx_id="TXTEST004",
        wallet_id="W002",
        tx_type="deposit",
        asset="USDT",
        amount="50.000000",
        timestamp="2026-11-03T12:14:22Z",
        status="pending",
    ),
    make_tx(
        tx_id="TXTEST005",
        wallet_id="W002",
        tx_type="deposit",
        asset="BTC",
        amount="0.0125",
        timestamp="2026-11-01T08:14:22Z",
        status="completed",
    ),
    make_tx(
        tx_id="TXTEST006",
        wallet_id="EXTERNAL",
        tx_type="deposit",
        asset="USDT",
        amount="50.000000",
        timestamp="2026-11-02T11:14:22Z",
        status="completed",
    ),
]


def fetch_one(conn, query):
    with conn.cursor() as cur:
        cur.execute(query)
        return cur.fetchone()[0]


def test_loading_same_rows_twice_is_idempotent(conn):
    first_inserted = load_transactions(conn, rows)
    second_inserted = load_transactions(conn, rows)

    result = fetch_one(conn, "SELECT COUNT(*) FROM transactions")

    assert first_inserted == 6
    assert second_inserted == 0
    assert result == 6


def test_amount_is_stored_in_minor_units(conn):
    load_transactions(conn, rows)

    result = fetch_one(
        conn, "SELECT amount_minor FROM transactions WHERE tx_id = 'TXTEST001'"
    )
    assert result is not None
    assert result == 100050


def test_created_at_is_stored_when_the_row_has_a_timestamp(conn):
    load_transactions(conn, rows)

    created_at = fetch_one(
        conn, "SELECT created_at FROM transactions WHERE tx_id = 'TXTEST002'"
    )
    assert created_at is not None
    assert created_at == datetime(2026, 11, 2, 10, 14, 22, tzinfo=UTC)


def test_sql_and_python_wallet_balances_agree(conn, tmp_path):
    load_transactions(conn, rows)

    csv_path = tmp_path / "transactions_clean.csv"
    with open(csv_path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    sql_balances = fetch_wallet_balances(conn, SQL_PATH)
    python_balances = get_ledger_balances(csv_path)

    assert diff_balances(sql_balances, python_balances) == []


def test_unknown_asset_raises_and_leaves_the_table_empty(conn):
    bad_rows = [
        make_tx(
            tx_id="TXTEST001",
            wallet_id="W001",
            tx_type="deposit",
            asset="NGN",
            amount="1000.50",
            timestamp="2026-11-02T09:14:22Z",
            status="completed",
        ),
        make_tx(
            tx_id="TXTEST002",
            wallet_id="W001",
            tx_type="withdrawal",
            asset="NGN",
            amount="100.00",
            timestamp="2026-11-02T10:14:22Z",
            status="completed",
        ),
        make_tx(
            tx_id="TXTEST003",
            wallet_id="W002",
            tx_type="deposit",
            asset="DOGE",
            amount="50.000000",
            timestamp="2026-11-02T11:14:22Z",
            status="completed",
        ),
    ]

    with pytest.raises(ValueError):
        load_transactions(conn, bad_rows)

    assert fetch_one(conn, "SELECT COUNT(*) FROM transactions") == 0
