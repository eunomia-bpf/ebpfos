#!/usr/bin/env python3
"""Extract observed sibling-exec cases and module totals from the console."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index object_view cloexec reader_task_view old_reader_tid exec_tid initial_fd_flags initial_entries initial_waiters initial_registered initial_active trigger_to_image_ns image_fd_flags image_fd_errno image_fd_view old_task_present held_entries held_interrupts last_interrupt held_readers held_waiters held_registered held_active held_writers new_wait_entries new_waiters new_registered new_active bytes_read payload_bad read_fd_view write_to_read_ns read_ns reader_close_ns final_entries final_readers release_waiters release_registered release_active exit_status extra_report_bytes".split()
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
    assert "PX1_CLIENT cases=24 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (24, 24, 0, 0, 12, 12, 12, 36, 24, 24, 0)))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["object_view"] == index // 12 + 1
        assert row["cloexec"] == (index // 6) % 2
        closed = row["cloexec"]
        assert row["reader_task_view"] == 3 - row["object_view"]
        assert row["old_reader_tid"] != row["exec_tid"]
        assert row["initial_fd_flags"] == closed
        assert row["image_fd_flags"] == (-1 if closed else 0)
        assert row["image_fd_errno"] == (9 if closed else 0)
        assert row["image_fd_view"] == row["read_fd_view"] == (0 if closed else row["object_view"])
        assert row["last_interrupt"] == -512 and row["held_readers"] == 1 - closed
        assert row["new_wait_entries"] == (0 if closed else 2)
        assert row["final_entries"] == 2 - closed and row["bytes_read"] == 32 * (1 - closed)
        assert all(row[k] == 1 for k in (
            "initial_entries", "initial_waiters", "initial_registered", "initial_active",
            "held_entries", "held_interrupts", "held_writers"))
        assert all(row[k] == 1 - closed for k in ("new_waiters", "new_registered", "new_active"))
        assert not any(row[k] for k in (
            "old_task_present", "held_waiters", "held_registered", "held_active", "payload_bad",
            "final_readers", "release_waiters", "release_registered", "release_active",
            "exit_status", "extra_report_bytes"))
        assert row["trigger_to_image_ns"] > 0
        assert all((row[k] > 0) == (not closed) for k in ("write_to_read_ns", "read_ns", "reader_close_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 24
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
