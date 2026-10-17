#!/usr/bin/env python3
"""Extract native KVM case records without rewriting raw output."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index policy tag first_delay second second_delay initial_pending initial_busy first_rc first_ns second_rc second_ns after_pending after_timer timer_wait_ns witness_pid witness_entries witness_active held_pending held_timer held_busy held_entries held_active hold_ns release_ns first_pid successor_pid successor_gap_ns first_before first_after second_before second_after peak final_entries final_pending final_timer final_active cleanup_rc".split()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_RESULT cases=36 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(word in raw for word in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        fields = re.findall(r"([a-z_]+)=(-?\d+)", line.split("PX1_ROW ", 1)[1])
        assert [key for key, _ in fields] == FIELDS, line
        row = {key: int(value) for key, value in fields}
        assert row["index"] == len(rows) and row["policy"] == len(rows) // 6
        assert row["tag"] == 0x9abc0000 + row["index"]
        assert all(row[key] == row["tag"] for key in ("first_before", "first_after", "second_before", "second_after"))
        assert row["final_entries"] == 2 and row["peak"] == 1
        assert row["witness_pid"] != row["first_pid"]
        assert not any(row[key] for key in ("final_pending", "final_timer", "final_active"))
        rows.append(row)
    assert len(rows) == 36
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
