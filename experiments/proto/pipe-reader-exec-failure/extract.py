#!/usr/bin/env python3
"""Extract failed-exec cases, preserving raw console interleavings."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index object_view format_failure cloexec reader_task_view reader_tid done_tid exec_tid initial_fd_flags initial_entries initial_waiters initial_registered initial_active exec_rc exec_errno exec_ns trigger_to_failure_report_ns failed_fd_flags failed_fd_view retained_entries retained_interrupts retained_readers retained_waiters retained_registered retained_active quiet_ns still_entries still_waiters still_registered still_active bytes_read payload_bad read_fd_view write_to_read_ns read_ns joined_fd_flags joined_fd_view after_entries after_interrupts after_readers after_waiters after_registered after_active reader_close_ns final_readers release_waiters release_registered release_active exit_status extra_report_bytes".split()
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
    assert totals == dict(zip(TOTALS, (24, 24, 0, 0, 24, 24, 24, 24, 0, 24, 0)))
    # Only these observed messages split rows 2, 12 and 22. Remove the messages
    # in a parsing view to rejoin existing tokens, never changing compressed raw.
    stamp = r"\[\s*\d+\.\d+\] "
    patterns = [
        stamp + re.escape("input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3") + r"\r?\n",
        stamp + re.escape("clocksource: Watchdog remote CPU 2 read timed out") + r"\r?\n",
        stamp + r"clocksource: Marking clocksource tsc unstable due to inter CPU skew\r?\n"
        + stamp + r"clocksource: CPU0\s+\d+ < CPU3\s+\d+ \(cycles\)\r?\n"
        + stamp + r"tsc: Marking TSC unstable due to clocksource watchdog\r?\n",
    ]
    view = raw
    repairs = []
    for pattern in patterns:
        view, count = re.subn(pattern, "", view)
        assert count <= 1
        repairs.append(count)
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["object_view"] == index // 12 + 1
        assert row["format_failure"] == (index // 6) % 2 and row["cloexec"] == (index // 3) % 2
        assert row["reader_task_view"] == 3 - row["object_view"]
        assert row["reader_tid"] == row["done_tid"] != row["exec_tid"]
        assert row["initial_fd_flags"] == row["failed_fd_flags"] == row["joined_fd_flags"] == row["cloexec"]
        assert row["failed_fd_view"] == row["joined_fd_view"] == row["read_fd_view"] == row["object_view"]
        assert row["exec_rc"] == -1 and row["exec_errno"] == (8 if row["format_failure"] else 2)
        assert all(row[k] == 1 for k in (
            "initial_entries", "initial_waiters", "initial_registered", "initial_active",
            "retained_entries", "retained_readers", "retained_waiters", "retained_registered", "retained_active",
            "still_entries", "still_waiters", "still_registered", "still_active", "after_entries", "after_readers"))
        assert not any(row[k] for k in (
            "retained_interrupts", "payload_bad", "after_interrupts", "after_waiters", "after_registered",
            "after_active", "final_readers", "release_waiters", "release_registered", "release_active",
            "exit_status", "extra_report_bytes"))
        assert row["bytes_read"] == 32
        assert all(row[k] > 0 for k in ("exec_ns", "trigger_to_failure_report_ns", "quiet_ns", "write_to_read_ns", "read_ns", "reader_close_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 24
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print(f"Parsing view rejoined fragments across message counts {repairs}; raw unchanged.")


if __name__ == "__main__":
    main()
