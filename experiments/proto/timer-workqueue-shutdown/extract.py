#!/usr/bin/env python3
"""Extract this native KVM run's small data table; leave raw bytes intact."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index policy queued shutdown tag queue_rc api_rc api_ns pending_after active_after entries_after timer_after fn_after before_tag after_tag rearm_rc rearm_pending finish_after_api_ns drain_ns future future_tag observe_ns final_timers final_work final_active final_pending final_fn".split()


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
        values = re.findall(r"([a-z_]+)=(-?\d+)", line.split("PX1_ROW ", 1)[1])
        assert [key for key, _ in values] == FIELDS, line
        row = {key: int(value) for key, value in values}
        assert row["index"] == len(rows) and row["policy"] == len(rows) // 6
        assert row["tag"] == 0x56780000 + row["index"]
        assert row["before_tag"] == row["after_tag"] == row["tag"]
        assert row["queue_rc"] == row["final_work"] == 1
        assert row["final_timers"] == 1 + row["future"]
        assert not any(row[key] for key in ("timer_after", "final_active", "final_pending", "final_fn"))
        if row["future"]:
            assert row["future_tag"] == row["tag"]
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
