import pytest

from fintech_pipeline import run_all
from fintech_pipeline.run_all import print_summary, run_stages


def passing():
    return 0


def failing():
    return 1


def recorder(calls, name, code):
    def stage():
        calls.append(name)
        return code

    return stage


def test_stages_passing_returns_zero_codes():
    stages = [
        ("ingest", passing),
        ("ledger", passing),
        ("reconcile", passing),
        ("rules", passing),
    ]

    results = run_stages(stages)
    assert [result["code"] for result in results] == [0, 0, 0, 0]


def test_failing_stage_skips_the_remaining_stages():
    stages = [
        ("ingest", passing),
        ("ledger", failing),
        ("reconcile", passing),
        ("rules", passing),
    ]
    results = run_stages(stages)
    assert [result["code"] for result in results] == [0, 1, None, None]


def test_keep_going_still_runs_the_remaining_stages():
    calls = []

    stages = [
        ("ingest", recorder(calls, "ingest", 0)),
        ("ledger", recorder(calls, "ledger", 1)),
        ("reconcile", recorder(calls, "reconcile", 0)),
        ("rules", recorder(calls, "rules", 0)),
    ]

    results = run_stages(stages, keep_going=True)

    assert [result["code"] for result in results] == [0, 1, 0, 0]
    assert calls == ["ingest", "ledger", "reconcile", "rules"]


def test_results_preserves_input_order():
    stages = [
        ("rules", passing),
        ("reconcile", passing),
        ("ledger", passing),
        ("ingest", passing),
    ]

    results = run_stages(stages)
    assert [result["stage"] for result in results] == [
        "rules",
        "reconcile",
        "ledger",
        "ingest",
    ]


def test_each_passed_stage_has_a_duration():
    stages = [
        ("ingest", passing),
        ("ledger", passing),
        ("reconcile", passing),
        ("rules", passing),
    ]

    results = run_stages(stages)
    assert all(result["seconds"] >= 0 for result in results)


def test_skipped_stage_has_zero_duration():
    stages = [
        ("ingest", failing),
        ("ledger", passing),
        ("reconcile", passing),
        ("rules", passing),
    ]

    results = run_stages(stages)

    assert results[1]["code"] is None
    assert results[1]["seconds"] == 0.0


def test_stage_that_returns_none_raises_value_error():
    with pytest.raises(ValueError, match="reconcile"):
        run_stages(
            [("ingest", passing), ("ledger", passing), ("reconcile", lambda: None)]
        )


def test_print_summary_shows_ok_failed_and_skipped(capsys):
    stages = [
        ("ingest", passing),
        ("ledger", failing),
        ("reconcile", passing),
        ("rules", passing),
    ]

    results = run_stages(stages)
    print_summary(results)

    out = capsys.readouterr().out

    assert "OK" in out
    assert "FAILED" in out
    assert "skipped" in out


def test_main_returns_1_when_a_stage_fails(monkeypatch):
    monkeypatch.setattr(run_all, "STAGES", [("ingest", passing), ("ledger", failing)])
    assert run_all.main([]) == 1


def test_main_returns_0_when_all_stages_pass(monkeypatch):
    monkeypatch.setattr(run_all, "STAGES", [("ingest", passing), ("ledger", passing)])
    assert run_all.main([]) == 0


def test_main_keep_going_flag_runs_later_stages(monkeypatch):
    calls = []

    stages = [
        ("ingest", recorder(calls, "ingest", 0)),
        ("ledger", recorder(calls, "ledger", 1)),
        ("reconcile", recorder(calls, "reconcile", 0)),
        ("rules", recorder(calls, "rules", 0)),
    ]

    monkeypatch.setattr(run_all, "STAGES", stages)
    assert run_all.main(["--keep-going"]) == 1
    assert calls == ["ingest", "ledger", "reconcile", "rules"]


def test_unexpected_exception_propagates():
    def boom():
        raise RuntimeError("bug")

    with pytest.raises(RuntimeError):
        run_stages([("ingest", boom)])


def test_main_runs_only_the_core_stages_without_db(monkeypatch):
    calls = []

    stages = [("ingest", recorder(calls, "ingest", 0))]

    monkeypatch.setattr(run_all, "STAGES", stages)
    assert run_all.main(["--keep-going"]) == 0
    assert calls == ["ingest"]


def test_main_with_db_appends_the_db_stages_after_core_ones(monkeypatch, capsys):
    calls = []

    stages = [
        ("ingest", recorder(calls, "ingest", 0)),
        ("ledger", recorder(calls, "ledger", 0)),
        ("reconcile", recorder(calls, "reconcile", 0)),
        ("rules", recorder(calls, "rules", 0)),
    ]

    db_stages = [
        ("load", recorder(calls, "load", 0)),
        ("cross-check", recorder(calls, "cross-check", 0)),
    ]

    monkeypatch.setattr(run_all, "STAGES", stages)
    monkeypatch.setattr(run_all, "DB_STAGES", db_stages)

    assert run_all.main(["--with-db"]) == 0
    assert calls == ["ingest", "ledger", "reconcile", "rules", "load", "cross-check"]
    assert "cross-check" in capsys.readouterr().out


def test_main_with_db_skips_the_db_stages_when_a_core_stage_fails(monkeypatch):
    calls = []

    stages = [
        ("ingest", recorder(calls, "ingest", 1)),
        ("ledger", recorder(calls, "ledger", 0)),
        ("reconcile", recorder(calls, "reconcile", 0)),
        ("rules", recorder(calls, "rules", 0)),
    ]

    db_stages = [
        ("load", recorder(calls, "load", 0)),
        ("cross-check", recorder(calls, "cross-check", 0)),
    ]

    monkeypatch.setattr(run_all, "STAGES", stages)
    monkeypatch.setattr(run_all, "DB_STAGES", db_stages)

    assert run_all.main(["--with-db"]) == 1
    assert calls == ["ingest"]
