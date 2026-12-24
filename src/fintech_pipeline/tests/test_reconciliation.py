import pytest

from fintech_pipeline.reconciliation import has_issues, index_by_id, reconcile


def row(tx_id, amount="1000.00", asset="NGN"):
    return {"tx_id": tx_id, "amount": amount, "asset": asset}


def test_perfect_match():
    internal = (row("tx001"), row("tx002"))
    provider = (row("tx001"), row("tx002"))

    result = reconcile(internal, provider)
    assert result == {
        "matched": ["tx001", "tx002"],
        "missing_in_provider": [],
        "missing_in_internal": [],
        "mismatches": [],
    }


def test_missing_in_internal():
    internal = (row("tx001"),)
    provider = (
        row("tx001"),
        row("tx002"),
    )

    result = reconcile(internal, provider)
    assert result["matched"] == ["tx001"]
    assert result["missing_in_internal"] == ["tx002"]


def test_missing_in_provider():
    internal = (
        row("tx001"),
        row("tx002"),
    )
    provider = (row("tx002"),)

    result = reconcile(internal, provider)
    assert result["matched"] == ["tx002"]
    assert result["missing_in_provider"] == ["tx001"]


def test_amount_mismatch():
    internal = (row("tx001"),)
    provider = (row("tx001", "2000.00"),)

    result = reconcile(internal, provider)
    assert result["mismatches"] == [
        {
            "tx_id": "tx001",
            "internal_asset": "NGN",
            "provider_asset": "NGN",
            "internal_amount": "1000.00",
            "provider_amount": "2000.00",
        }
    ]


def test_asset_mismatch():
    internal = (row("tx001"),)
    provider = (row("tx001", asset="USD"),)

    with pytest.raises(ValueError):
        reconcile(internal, provider)


def test_formatting_difference_counts_as_match():
    internal = (row("tx001", "1000.0"),)
    provider = (row("tx001", "1000.00"),)

    result = reconcile(internal, provider)
    assert result["matched"] == ["tx001"]
    assert result["mismatches"] == []


def test_duplicate_tx_id_raises_value_error():
    rows = [row("tx001"), row("tx001")]
    with pytest.raises(ValueError, match="tx001"):
        index_by_id(rows)


def test_blank_tx_raises_value_error():
    rows = [row(" ")]
    with pytest.raises(ValueError, match="tx_id"):
        index_by_id(rows)


def test_missing_tx_id_raises_value_error():
    rows = [{"amount": "1000.00", "asset": "NGN"}]
    with pytest.raises(ValueError, match="tx_id"):
        index_by_id(rows)


def test_has_issues_returns_false_for_perfect_match():
    internal = (row("tx001", "1000.0"),)
    provider = (row("tx001", "1000.00"),)

    result = reconcile(internal, provider)
    assert has_issues(result) is False


def test_has_issues_returns_true_for_mismatch():
    internal = (row("tx001", "1000.0"),)
    provider = (row("tx002", "1000.00"),)

    result = reconcile(internal, provider)
    assert has_issues(result) is True


def test_internal_unsupported_asset_raises_value_error():
    internal = (row("tx001", asset="DOGE"),)
    provider = (row("tx001", asset="DOGE"),)

    with pytest.raises(ValueError, match="Unsupported internal asset for tx001: DOGE"):
        reconcile(internal, provider)


def test_unsupported_provider_asset_raises_value_error():
    internal = [row("tx001", asset="NGN")]
    provider = [row("tx001", asset="DOGE")]

    with pytest.raises(ValueError, match="Unsupported provider asset for tx001: DOGE"):
        reconcile(internal, provider)
