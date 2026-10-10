#!/usr/bin/env python3
"""Extract case rows and module totals; preserve original compressed console."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index creator_view reader_task_view changed_view retained_view new_view initial_waiters initial_writers eof_waiters after_alias_writers eof_before_last_close quiet_ns payload_bytes payload_bad write_to_read_ns last_close_to_eof_ns first_wait_ns second_wait_ns reader_pid child_status eof_rc".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads".split()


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
    assert "PX1_CLIENT cases=12 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = list(re.finditer(r"\[\s*\d+\.\d+\] PX1_RESULT ([^\r\n]+)\r?\n", raw))
    assert len(summaries) == 1
    summary = summaries[0]
    totals = fields(summary.group(1), TOTALS)
    assert totals == dict(zip(TOTALS, (24, 24, 0, 0, 36, 24, 24)))
    # Observed run: module-unload printk split row 11's initial_waiters token.
    # Remove ONLY that captured module-summary event from the parsing view.
    view = raw[:summary.start()] + raw[summary.end():]
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        assert row["index"] == len(rows) and row["creator_view"] == len(rows) // 6 + 1
        assert row["retained_view"] == row["creator_view"]
        assert row["reader_task_view"] == row["changed_view"] == row["new_view"] == 3 - row["creator_view"]
        assert all(row[k] == 1 for k in ("initial_waiters", "initial_writers", "eof_waiters", "after_alias_writers"))
        assert row["payload_bytes"] == 32
        assert not any(row[k] for k in ("eof_before_last_close", "payload_bad", "child_status", "eof_rc"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 12
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print("Module-summary printk removed from parsing view only; compressed raw unchanged.")


if __name__ == "__main__":
    main()
