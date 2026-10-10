#!/usr/bin/env python3
"""Extract complete native KVM records without changing the raw console."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index policy tag delay_jiffies expiry_jiffies before_jiffies after_jiffies pending_before timer_before api_rc api_ns pending_after timer_after entries_after active_after observed seen_tag callback_delay_ns callback_vs_expiry_ticks observe_ns cleanup_rc final_entries final_pending final_timer final_active destroy_ns".split()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode()
    assert "PX1_RESULT cases=24 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(word in raw for word in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        fields = re.findall(r"([a-z_]+)=(-?\d+)", line.split("PX1_ROW ", 1)[1])
        assert [key for key, _ in fields] == FIELDS, line
        row = {key: int(value) for key, value in fields}
        assert row["index"] == len(rows) and row["policy"] == len(rows) // 6
        assert row["tag"] == 0x67890000 + row["index"]
        assert row["pending_before"] == row["timer_before"] == 1
        assert row["final_entries"] == row["observed"]
        assert not any(row[key] for key in ("cleanup_rc", "final_pending", "final_timer", "final_active"))
        if row["observed"]:
            assert row["seen_tag"] == row["tag"]
        rows.append(row)
    assert len(rows) == 24
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
