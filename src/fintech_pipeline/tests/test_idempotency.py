import pytest

from fintech_pipeline.idempotency import load_processed_ids, process_batch


def make_txs(*ids):
    return [
        {
            "tx_id": i,
            "wallet_id": "w001",
            "amount": "1000.00",
            "type": "deposit",
            "status": "completed",
            "asset": "NGN",
        }
        for i in ids
    ]


def test_first_run_processes_everything(tmp_path):
    state = tmp_path / "state" / "processed_ids.json"
    result = process_batch(make_txs("tx001", "tx002", "tx003"), state)
    assert result == {"new": 3, "skipped": 0}


def test_rerunning_same_batch_skips_everything(tmp_path):
    state = tmp_path / "processed_ids.json"
    batch = make_txs("tx001", "tx002", "tx003")
    process_batch(batch, state)
    result = process_batch(batch, state)
    assert result == {"new": 0, "skipped": 3}


def test_partial_overlap(tmp_path):
    state = tmp_path / "processed_ids.json"
    process_batch(make_txs("tx001", "tx002"), state)
    result = process_batch(make_txs("tx001", "tx002", "tx003"), state)
    assert result == {"new": 1, "skipped": 2}


def test_missing_state_file_loads_empty_set(tmp_path):
    assert load_processed_ids(tmp_path / "nope.json") == set()


def test_duplicate_inside_one_batch_is_applied_once(tmp_path):
    state = tmp_path / "processed_ids.json"
    result = process_batch(make_txs("tx001", "tx001"), state)
    assert result == {"new": 1, "skipped": 1}


def test_failure_does_not_mark_ids_as_processed(tmp_path):
    state = tmp_path / "processed_ids.json"
    bad = make_txs("tx001")
    bad[0]["asset"] = "DOGE"  # unknown asset -> ValueError in build_entries
    with pytest.raises(ValueError):
        process_batch(bad, state)
    assert load_processed_ids(state) == set()
