#!/usr/bin/env python3
"""Extract measured partial SCM_RIGHTS installation and file lifetimes."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index first_view second_view task_view free_slots soft_limit fill_errno filler_count ancillary_capacity received_bytes msg_flags truncated installed_count first_fd second_fd first_flags second_flags installed_first_view installed_second_view receive_ns empty_errno after_first_readers after_second_readers after_first_entries after_second_entries data_first_bytes data_second_bytes data_first_bad data_second_bad read_first_ns read_second_ns hold_ns held_first_readers held_second_readers close_first_ns close_second_ns final_first_readers final_second_readers final_first_entries final_second_entries".split()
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
    assert "PX1_CLIENT cases=36 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (72, 72, 0, 0, 36, 36, 0, 36, 0, 72, 0)))
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["first_view"] == index // 18 + 1
        assert row["second_view"] == row["task_view"] == 3 - row["first_view"]
        slots = (index // 6) % 3
        assert row["free_slots"] == row["installed_count"] == slots
        assert row["soft_limit"] == 32 and row["fill_errno"] == 24 and row["filler_count"] >= 2
        assert row["ancillary_capacity"] == 24 and row["received_bytes"] == 1
        assert row["empty_errno"] == 11 and row["truncated"] == int(slots < 2)
        assert row["msg_flags"] == (1 << 30) | (8 if slots < 2 else 0)
        for i, prefix in enumerate(("first", "second")):
            installed = i < slots
            assert row[prefix + "_flags"] == (1 if installed else -1)
            assert row["installed_" + prefix + "_view"] == (row[prefix + "_view"] if installed else 0)
            assert row["after_" + prefix + "_readers"] == row["held_" + prefix + "_readers"] == int(installed)
            assert row["data_" + prefix + "_bytes"] == (32 if installed else 0)
            assert row["final_" + prefix + "_entries"] == int(installed)
            assert row[prefix + "_fd"] >= 0 if installed else row[prefix + "_fd"] == -1
            assert (row["read_" + prefix + "_ns"] > 0) == installed
            assert (row["close_" + prefix + "_ns"] > 0) == installed
            assert not any(row[k] for k in (
                "after_" + prefix + "_entries", "data_" + prefix + "_bad", "final_" + prefix + "_readers"))
        assert row["receive_ns"] > 0 and (row["hold_ns"] > 0) == (slots > 0)
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 36
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
