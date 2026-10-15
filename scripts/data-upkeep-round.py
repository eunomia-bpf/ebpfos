#!/usr/bin/env python3
"""Run one data-upkeep round and publish it as at most one commit.

Coordinator directive (2026-10-11): the documentation/data lane made ~10 tiny
commits in 25 minutes, competing with six compiler lanes for the git lock.
So a round now collects every new record and every aged-raw retirement, folds
the inventory refresh in, and publishes a single commit. A timestamp under
`.git/` enforces at most one commit per 30 minutes; a throttled round still
does its inspection/analysis/cleanup and leaves the index changes staged for
the next commit.

Reuses `results-records.py` and `result-record-batches.py`; this file only
orchestrates them and suppresses their per-batch commits.
"""
import argparse
import importlib.util
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("batches", HERE / "result-record-batches.py")
batches = importlib.util.module_from_spec(_SPEC)
sys.modules["batches"] = batches  # so forked pool workers can pickle inspect_one
_SPEC.loader.exec_module(batches)
records = batches.records

STAMP = batches.ROOT / ".git" / "omp-data-upkeep-last"
INTERVAL = 30 * 60



def staged_changes(path):
    """Return the staged diff for path; empty means index matches HEAD."""
    return batches.git(["diff", "--cached", "--", path])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=40)
    parser.add_argument("--message", default="docs(data): record round and retire published raw")
    parser.add_argument("--include", action="append", default=[],
                        help="extra paths to fold into this round's single commit")
    parser.add_argument("--force", action="store_true",
                        help="commit even if less than 30 minutes since the last round commit")
    args = parser.parse_args()

    collected = []

    def collect(paths, message):
        collected.extend(paths)
        return batches.git(["rev-parse", "HEAD"])

    # One round: reconcile, record every blank run, retire every aged one.
    original_publish = batches.publish
    batches.publish = collect
    try:
        records.inventory()
        batches.record(args.batch_size, args.jobs)
        batches.cleanup()
    finally:
        batches.publish = original_publish

    # Include any data paths a throttled earlier round left staged, so a
    # carried-over record is committed together with its index row.
    data_paths = set(batches.inventory_paths()) | {
        p for p in collected if p.startswith("docs/history/data/")} | set(
        batches.git(["ls-files", "-o", "-m", "--",
                     "docs/history/data/"]).splitlines()) | {
        "scripts/result-record-batches.py", "docs/history/data/REVIEW.md",
        "scripts/data-upkeep-round.py",
        *(p for a in args.include for p in a.split(","))}
    batches.git(["add", "--", *sorted(data_paths)])
    changed = batches.git(["diff", "--cached", "--name-only", "--",
                           *sorted(data_paths)]).splitlines()
    if not changed:
        print("No data changes this round; no commit", flush=True)
        return

    last = STAMP.stat().st_mtime if STAMP.exists() else 0
    if not args.force and time.time() - last < INTERVAL:
        remaining = int((INTERVAL - (time.time() - last)) / 60) + 1
        print(f"Throttled: last round commit {int((time.time() - last) / 60)} min ago; "
              f"leaving {len(changed)} paths staged for the next commit (~{remaining} min)", flush=True)
        return

    batches.publish(sorted(changed), args.message)
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    STAMP.write_text(str(time.time()))


if __name__ == "__main__":
    main()
