import pytest

from fintech_pipeline.rules import (
    flag_frequent_initiated_deposits,
    flag_frequent_withdrawals,
    flag_large_transactions,
)


def make_tx(
    tx_id="tx001",
    wallet_id="w001",
    amount="10000.00",
    asset="NGN",
    tx_type="deposit",
    status="completed",
    timestamp="2026-11-03T10:00:00",
):
    return {
        "tx_id": tx_id,
        "wallet_id": wallet_id,
        "amount": amount,
        "asset": asset,
        "type": tx_type,
        "status": status,
        "timestamp": timestamp,
    }


def test_amount_below_threshold_is_not_flagged():
    rows = [make_tx(amount="4999999.99")]

    assert flag_large_transactions(rows) == []


def test_amount_at_threshold_is_flagged():
    rows = [make_tx(amount="5000000.00")]
    flags = flag_large_transactions(rows)

    assert len(flags) == 1
    assert flags[0].rule == "large_transaction"
    assert flags[0].wallet_id == "w001"
    assert flags[0].tx_id == "tx001"


def test_pending_large_transaction_is_ignored():
    rows = [make_tx(amount="5000000.00", status="pending")]
    flags = flag_large_transactions(rows)

    assert flags == []


def test_unknown_asset_raise_value_error():
    rows = [make_tx(asset="DOGE")]
    with pytest.raises(ValueError):
        flag_large_transactions(rows)


def withdrawals(count, day="2026-11-03"):
    return [
        make_tx(tx_id=f"{day}-{i}", tx_type="withdrawal", timestamp=f"{day}T1{i}:00:00")
        for i in range(count)
    ]


def test_three_withdrawals_in_a_day_is_not_flagged():
    assert flag_frequent_withdrawals(withdrawals(3)) == []


def test_four_withdrawals_in_a_day_gets_flagged():
    flags = flag_frequent_withdrawals(withdrawals(4))

    assert len(flags) == 1
    assert flags[0].rule == "frequent_withdrawals"
    assert flags[0].tx_id == ""
    assert "4" in flags[0].reason


def test_four_withdrawals_over_two_days_is_not_flagged():
    rows = withdrawals(2, "2026-11-03") + withdrawals(2, "2026-11-04")
    assert flag_frequent_withdrawals(rows) == []


def deposit_attempts(statuses, day="2026-11-03"):
    return [
        make_tx(
            tx_id=f"{day}-{i}",
            tx_type="deposit",
            status=status,
            timestamp=f"{day}T1{i}:00:00",
        )
        for i, status in enumerate(statuses)
    ]


def test_five_initiated_deposits_in_a_day_is_not_flagged():
    assert flag_frequent_initiated_deposits(deposit_attempts(["completed"] * 5)) == []


def test_six_initiated_deposits_in_a_day_gives_a_flag():
    flags = flag_frequent_initiated_deposits(deposit_attempts(["completed"] * 6))

    assert len(flags) == 1
    assert flags[0].rule == "frequent_initiated_deposits"
    assert flags[0].tx_id == ""
    assert "6" in flags[0].reason


def test_pending_and_failed_attempts_count_towards_the_limit():
    statuses = ["completed"] * 3 + ["pending"] * 2 + ["failed"]
    flags = flag_frequent_initiated_deposits(deposit_attempts(statuses))

    assert len(flags) == 1


def test_six_deposits_over_two_days_is_not_flagged():
    rows = deposit_attempts(["completed"] * 3, "2026-11-03") + deposit_attempts(
        ["completed"] * 3, "2026-11-04"
    )

    assert flag_frequent_initiated_deposits(rows) == []


def test_statuses_option_limits_what_is_counted():
    statuses = ["completed"] * 3 + ["pending"] * 2 + ["failed"]
    rows = deposit_attempts(statuses)

    assert (
        flag_frequent_initiated_deposits(
            rows,
            statuses=("completed",),
        )
        == []
    )
