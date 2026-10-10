#!/usr/bin/env python3
"""Extract queued SCM_RIGHTS ownership and cleanup measurements."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index object_view action task_view source_fd source_errno held_source_errno sent_bytes send_ns source_close_ns no_fd_readers sender_close_ns no_sender_readers queued_message hold_ns held_readers held_entries held_active held_waiters held_registered action_ns recv_bytes recv_flags control_truncated received_fd received_fd_flags received_view after_action_readers data_bytes data_bad read_ns final_fd_close_ns close_to_release_observed_ns final_readers final_entries final_interrupts release_waiters release_registered release_active".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits reader_releases dirty_releases".split()


def fields(text, names):
    pairs = re.findall(r"([a-z_]+)=(-?\d+)", text)
    assert [key for key, _ in pairs] == names, text
    return {key: int(value) for key, value in pairs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_CLIENT cases=36 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (36, 36, 0, 0, 12, 12, 0, 12, 0, 36, 0)))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["object_view"] == index // 18 + 1
        assert row["action"] == (index // 6) % 3 and row["task_view"] == 3 - row["object_view"]
        action = row["action"]
        assert row["source_errno"] == row["held_source_errno"] == 9
        assert all(row[k] == 1 for k in ("sent_bytes", "no_fd_readers", "no_sender_readers", "queued_message", "held_readers"))
        assert not any(row[k] for k in (
            "held_entries", "held_active", "held_waiters", "held_registered", "data_bad",
            "final_readers", "final_interrupts", "release_waiters", "release_registered", "release_active"))
        assert row["recv_bytes"] == (-1 if action == 2 else 1)
        assert row["recv_flags"] == (0 if action == 2 else (1 << 30) | (8 if action == 1 else 0))
        assert row["control_truncated"] == int(action == 1)
        assert row["after_action_readers"] == row["final_entries"] == int(action == 0)
        assert row["data_bytes"] == (32 if action == 0 else 0)
        assert row["received_view"] == (row["object_view"] if action == 0 else 0)
        assert row["received_fd_flags"] == (1 if action == 0 else -1)
        assert row["received_fd"] >= 0 if action == 0 else row["received_fd"] == -1
        assert all(row[k] > 0 for k in ("send_ns", "source_close_ns", "sender_close_ns", "hold_ns", "action_ns", "close_to_release_observed_ns"))
        assert all((row[k] > 0) == (action == 0) for k in ("read_ns", "final_fd_close_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 36
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
