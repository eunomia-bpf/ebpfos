#!/usr/bin/env python3
"""Extract observed case rows; preserve compressed KVM console unchanged."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index old_view rebind replacement_view reader_task_view target_fd source_fd dup_rc dup_error dup_ns signal_to_handler_ns signal_to_rewait_ns old_entries_after old_interrupts old_interrupt_rc old_waiters_after new_entries_after new_interrupts new_waiters_after returned_view unselected_queued wrong_write_quiet_ns selected_entries_eof wrong_close_quiet_ns payload_bytes payload_bad write_to_read_ns close_to_eof_ns drain_bytes drain_bad final_old_waiters final_new_waiters child_status eof_rc".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits".split()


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
    summaries = list(re.finditer(r"\[\s*\d+\.\d+\] PX1_RESULT ([^\r\n]+)\r?\n", raw))
    assert len(summaries) == 1
    summary = summaries[0]
    totals = fields(summary.group(1), TOTALS)
    assert totals == dict(zip(TOTALS, (48, 48, 0, 0, 72, 48, 48, 96, 24)))
    # Only these two observed printk events split case rows. Keep original raw.
    view = raw[:summary.start()] + raw[summary.end():]
    view, repairs = re.subn(r"\[\s*\d+\.\d+\] tsc: Marking TSC unstable due to clocksource watchdog\r?\n", "", view)
    assert repairs <= 1
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        assert row["index"] == len(rows)
        assert row["old_view"] == len(rows) // 12 + 1 and row["rebind"] == (len(rows) // 6) % 2
        swap = row["rebind"]
        assert row["replacement_view"] == row["reader_task_view"] == 3 - row["old_view"]
        assert row["returned_view"] == (row["replacement_view"] if swap else row["old_view"])
        assert row["target_fd"] != row["source_fd"]
        assert row["dup_rc"] == (row["target_fd"] if swap else -1)
        assert row["old_entries_after"] == 2 - swap and row["old_interrupts"] == 1
        assert row["old_interrupt_rc"] == -512 and row["old_waiters_after"] == 1 - swap
        assert row["new_entries_after"] == row["new_waiters_after"] == swap and row["new_interrupts"] == 0
        assert row["selected_entries_eof"] == 3 - swap
        assert row["unselected_queued"] == row["payload_bytes"] == row["drain_bytes"] == 32
        assert not any(row[k] for k in ("dup_error", "payload_bad", "drain_bad", "final_old_waiters", "final_new_waiters", "child_status", "eof_rc"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 24
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print(f"Parsing view removed module summary and {repairs} exact TSC printk; compressed raw unchanged.")


if __name__ == "__main__":
    main()
