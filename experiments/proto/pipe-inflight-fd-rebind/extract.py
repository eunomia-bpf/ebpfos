#!/usr/bin/env python3
"""Extract entered-call and subsequent-call data without altering raw output."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index old_view rebind new_view reader_task_view reader_tid target_fd source_fd dup_rc dup_ns fd_view_after_dup old_held_entries old_held_readers old_held_waiters new_held_entries before_first_quiet_ns first_bytes first_bad first_fd_view_after old_readers_after_first old_entries_after_first new_queued_after_first new_entries_after_first old_write_to_first_ns second_bytes second_bad second_fd_view second_read_ns old_entries_eof new_entries_eof selected_waiters_eof before_eof_quiet_ns close_to_eof_ns old_interrupts new_interrupts drain_bytes drain_bad eof_rc".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits reader_releases".split()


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
    assert totals == dict(zip(TOTALS, (48, 48, 0, 0, 84, 60, 48, 84, 0, 48)))
    # Observed three-line clock diagnostic split row 1's new_entries token.
    # Join its existing fragments in a parsing view; preserve compressed raw.
    block = (r"\[\s*\d+\.\d+\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r?\n"
             r"\[\s*\d+\.\d+\] clocksource: CPU2\s+\d+ < CPU0\s+\d+ \(cycles\)\r?\n"
             r"\[\s*\d+\.\d+\] tsc: Marking TSC unstable due to clocksource watchdog\r?\n")
    view, repairs = re.subn(block, "", raw)
    assert repairs <= 1
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        assert row["index"] == len(rows)
        assert row["old_view"] == len(rows) // 12 + 1 and row["rebind"] == (len(rows) // 6) % 2
        swap = row["rebind"]
        selected = 3 - row["old_view"] if swap else row["old_view"]
        assert row["new_view"] == row["reader_task_view"] == 3 - row["old_view"]
        assert row["fd_view_after_dup"] == row["first_fd_view_after"] == row["second_fd_view"] == selected
        assert row["dup_rc"] == (row["target_fd"] if swap else -1) and row["source_fd"] != row["target_fd"]
        assert row["old_held_entries"] == row["old_held_readers"] == row["old_held_waiters"] == row["old_entries_after_first"] == 1
        assert row["old_readers_after_first"] == 1 - swap and row["new_queued_after_first"] == 32
        assert row["first_bytes"] == row["second_bytes"] == 32
        assert row["old_entries_eof"] == 3 - 2 * swap and row["new_entries_eof"] == 2 * swap
        assert row["selected_waiters_eof"] == 1 and row["drain_bytes"] == 32 * (1 - swap)
        assert not any(row[k] for k in ("new_held_entries", "new_entries_after_first", "first_bad", "second_bad", "old_interrupts", "new_interrupts", "drain_bad", "eof_rc"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 24
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print(f"Parsing view joined fragments across {repairs} exact clock diagnostic block; raw unchanged.")


if __name__ == "__main__":
    main()
