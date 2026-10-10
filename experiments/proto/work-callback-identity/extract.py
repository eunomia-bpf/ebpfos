#!/usr/bin/env python3
"""Extract native KVM case data without changing compressed raw output."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index policy tag initial_busy witness_pid witness_active drain_rc drain_ns bind_ns after_bind_busy before_new_active queued observed_held observe_ns held_entries held_active early_rc early_ns early_active final_join_ns old_pid new_pid new_saw_other peak new_vs_old_finish_ns old_before old_after new_before new_after old_tag_before old_tag_after new_tag_before new_tag_after final_entries final_active final_pending final_timer".split()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_RESULT cases=18 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(word in raw for word in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        fields = re.findall(r"([a-z_]+)=(-?\d+)", line.split("PX1_ROW ", 1)[1])
        assert [key for key, _ in fields] == FIELDS, line
        row = {key: int(value) for key, value in fields}
        assert row["index"] == len(rows) and row["policy"] == len(rows) // 6
        assert row["tag"] == 0xabcd0000 + row["index"]
        assert all(row[key] == row["tag"] for key in ("old_tag_before", "old_tag_after", "new_tag_before", "new_tag_after"))
        assert row["old_before"] == row["old_after"] == 1
        assert row["new_before"] == row["new_after"] == 2
        assert row["final_entries"] == 2 and row["witness_pid"] != row["old_pid"]
        assert not any(row[key] for key in ("final_active", "final_pending", "final_timer"))
        rows.append(row)
    assert len(rows) == 18
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
