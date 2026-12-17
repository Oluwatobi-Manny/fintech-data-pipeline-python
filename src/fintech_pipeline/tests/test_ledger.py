import pytest

from fintech_pipeline.ledger import (
    EXTERNAL,
    LedgerEntry,
    LedgerImbalanceError,
    build_entries,
    calculate_balance,
    check_ledger_balanced,
    find_overdrafts,
)

# Create transactions


def make_tx(
    tx_id="tx001",
    wallet_id="w001",
    amount="1000.00",
    tx_type="deposit",
    status="completed",
    asset="NGN",
):
    return {
        "tx_id": tx_id,
        "wallet_id": wallet_id,
        "amount": amount,
        "type": tx_type,
        "status": status,
        "asset": asset,
    }


def test_completed_deposit_produces_two_entries_that_sum_to_zero():
    entries = build_entries(make_tx())

    assert len(entries) == 2
    assert sum(e.amount_minor for e in entries) == 0

    wallet_entry = next(e for e in entries if e.account == "w001")
    external_entry = next(e for e in entries if e.account == EXTERNAL)

    assert wallet_entry.amount_minor == 100000
    assert external_entry.amount_minor == -100000


def test_calculate_balances_after_deposit_and_withdrawal():
    entries = build_entries(make_tx("tx002", amount="1000.00", tx_type="deposit"))
    entries += build_entries(make_tx("tx002", amount="250.50", tx_type="withdrawal"))

    balances = calculate_balance(entries)

    assert balances[("w001", "NGN")] == 74950
    assert balances[(EXTERNAL, "NGN")] == -74950


def test_check_ledger_balanced_raises_when_entries_do_not_add_up():
    entries = [
        LedgerEntry("tx003", "w002", "USD", 100),
        LedgerEntry("tx003", EXTERNAL, "USD", -90),
    ]
    with pytest.raises(LedgerImbalanceError, match="tx003"):
        check_ledger_balanced(entries)


@pytest.mark.parametrize(
    "status, tx_type",
    [("pending", "deposit"), ("failed", "withdrawal"), ("completed", "transfer")],
)
def test_other_transactions_create_no_entries(status, tx_type):
    assert build_entries(make_tx(status=status, tx_type=tx_type)) == []


def test_withdrawal_is_reverse_of_a_deposit():
    entries = build_entries(make_tx(tx_type="withdrawal", amount="5.00"))

    by_account = {e.account: e.amount_minor for e in entries}
    assert by_account == {"w001": -500, EXTERNAL: 500}


def test_overdrafts_flag_wallets_but_not_external():
    entries = build_entries(
        make_tx(tx_id="tx001", wallet_id="w001", amount="40.00", tx_type="withdrawal")
    )
    entries += build_entries(
        make_tx(tx_id="tx002", wallet_id="w002", amount="100.00", tx_type="deposit")
    )

    overdrafts = find_overdrafts(calculate_balance(entries))
    assert overdrafts == {("w001", "NGN"): -4000}


def test_unknown_asset_raises_value_error():
    with pytest.raises(ValueError):
        build_entries(make_tx(asset="USD"))


def test_negative_amount_raises_value_error():
    with pytest.raises(ValueError):
        build_entries(make_tx(amount="-90.00"))
