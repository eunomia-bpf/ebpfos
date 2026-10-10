#!/usr/bin/env python3
"""Extract native KVM case data without changing the compressed raw console."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index policy state zero tag delay_jiffies remove_rc pending_before timer_before remaining_before modify_rc modify_ns pending_after timer_after remaining_after entries_after observed observe_ns before_resume enable_rc resume_rc resumed resume_ns callback_delay_ns seen_tag final_entries final_pending final_timer cleanup_rc".split()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_RESULT cases=48 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(word in raw for word in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        fields = re.findall(r"([a-z_]+)=(-?\d+)", line.split("PX1_ROW ", 1)[1])
        assert [key for key, _ in fields] == FIELDS, line
        row = {key: int(value) for key, value in fields}
        assert row["index"] == len(rows) and row["policy"] == len(rows) // 6
        assert row["state"] == row["policy"] // 2
        assert row["tag"] == 0x89ab0000 + row["index"] == row["seen_tag"]
        assert row["final_entries"] == 1
        assert not row["final_pending"] and not row["final_timer"]
        rows.append(row)
    assert len(rows) == 48
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
