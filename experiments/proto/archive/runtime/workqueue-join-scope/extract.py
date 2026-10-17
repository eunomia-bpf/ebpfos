#!/usr/bin/env python3
"""Extract all case data from the unchanged compressed KVM console."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index policy tag initial_entries initial_active initial_busy old_pid new_pid old_nice new_nice peak first_returned first_observe_ns new_done_active post_new_returned post_new_observe_ns middle_active middle_entries middle_busy api_rc api_ns api_return_active api_return_busy api_vs_new_release_ns api_vs_old_release_ns destination_flush_ns after_destination_active final_join_ns final_entries final_active final_pending old_tag_before old_tag_after new_tag_before new_tag_after".split()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_RESULT cases=18 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        fields = re.findall(r"([a-z_]+)=(-?\d+)", line.split("PX1_ROW ", 1)[1])
        assert [key for key, _ in fields] == FIELDS, line
        row = {key: int(value) for key, value in fields}
        assert row["index"] == len(rows) and row["policy"] == len(rows) // 6
        assert row["tag"] == 0xcdef0000 + row["index"]
        assert all(row[key] == row["tag"] for key in ("old_tag_before", "old_tag_after", "new_tag_before", "new_tag_after"))
        assert row["initial_entries"] == row["initial_active"] == row["peak"] == row["final_entries"] == 2
        assert row["middle_active"] == row["new_done_active"] == 1
        assert row["old_pid"] != row["new_pid"]
        assert row["final_active"] == row["final_pending"] == row["first_returned"] == 0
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
