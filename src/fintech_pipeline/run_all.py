import argparse
import importlib
import sys
import time
from functools import partial
from pathlib import Path

from fintech_pipeline.pipeline import PipelineError, run_pipeline

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT_DIR / "data" / "transactions.csv"
OUTPUT_DIR = ROOT_DIR / "output"


def run_ingest():
    """Run the ingestion pipeline."""
    try:
        summary = run_pipeline(RAW_PATH, OUTPUT_DIR)

    except FileNotFoundError as error:
        print(f"Required file not found: {error}", file=sys.stderr)
        return 1

    except PipelineError as error:
        print(f"Ingestion failed: {error}", file=sys.stderr)
        return 1

    except (ValueError, KeyError, TypeError) as error:
        print(f"Could not run ingestion: {error}", file=sys.stderr)
        return 1

    except OSError as error:
        print(f"Could not save output: {error}", file=sys.stderr)
        return 1

    print(
        "Ingestion complete:"
        f"\n {summary['total']} total, "
        f"\n {summary['clean']} clean, "
        f"\n {summary['rejected']} rejected, "
        f"\n {summary['duplicates']} duplicates."
    )
    return 0


def _call_main(module_name):
    module = importlib.import_module(f"fintech_pipeline.{module_name}")
    return module.main()


STAGES = [
    ("ingest", run_ingest),
    ("ledger", partial(_call_main, "ledger")),
    ("rules", partial(_call_main, "rules")),
    ("reconcile", partial(_call_main, "reconciliation")),
]

DB_STAGES = [
    ("load", partial(_call_main, "sql.db")),
    ("cross-check", partial(_call_main, "queries")),
]


def run_stages(stages, keep_going=False):
    """Run stages in order and record their exit codes and durations."""
    results = []
    stopped = False

    for name, stage_function in stages:
        if stopped:
            results.append({"stage": name, "code": None, "seconds": 0.0})
            continue

        start = time.perf_counter()
        code = stage_function()
        elapsed = time.perf_counter() - start

        if code not in (0, 1):
            raise ValueError(
                f"Stage {name!r} returned {code!r}; stages must return 0 or 1"
            )

        if code != 0 and not keep_going:
            stopped = True

        results.append({"stage": name, "code": code, "seconds": elapsed})

    return results


def print_summary(results):
    """Print status and duration of each pipeline stage."""
    print("\n Pipeline Summary:")
    width = max((len(result["stage"]) for result in results), default=0)

    for result in results:
        code = result["code"]
        if code is None:
            status, took = "skipped", "-"
        elif code == 0:
            status = "OK"
            took = f"{result['seconds']:.2f}s"
        else:
            status = "FAILED"
            took = f"{result['seconds']:.2f}s"
        print(f"   {result['stage']:{width}} {status:<8} {took}")


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description="Run all fintech data pipeline stages")

    parser.add_argument(
        "--keep-going",
        action="store_true",
        help="keep running later stages after a stage fails",
    )

    parser.add_argument(
        "--with-db",
        action="store_true",
        help="after rules, also load transactions into PostgreSQL and cross-check balances",
    )
    args = parser.parse_args(argv)

    stages = STAGES + DB_STAGES if args.with_db else STAGES
    results = run_stages(stages, keep_going=args.keep_going)
    print_summary(results)

    failed = any(result["code"] not in (None, 0) for result in results)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
