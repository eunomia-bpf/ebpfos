#!/usr/bin/env python3
"""Extract observed file owners installed by repeated SCM_RIGHTS peeks."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index object_view action task_view source_errno initial_readers first_fd first_fd_flags first_view first_bytes first_msg_flags first_truncated first_readers first_readable first_peek_ns second_fd second_fd_flags second_view second_bytes second_msg_flags second_truncated second_readers second_readable second_peek_ns consumed_bytes consumed_truncated consumed_readable empty_errno discard_ns after_queue_readers after_queue_entries after_queue_active data_first_bytes data_second_bytes data_first_bad data_second_bad read_first_ns read_second_ns first_close_ns after_first_readers hold_ns held_readers last_close_ns close_to_release_observed_ns final_readers final_entries final_interrupts release_waiters release_registered release_active".split()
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
    assert totals == dict(zip(TOTALS, (36, 36, 0, 0, 48, 48, 0, 48, 0, 36, 0)))
    # This observed diagnostic split row 12 after last_close_ns. Rejoin only
    # existing fragments in a parsing view, preserving the compressed console.
    pattern = r"\[\s*\d+\.\d+\] clocksource: Watchdog remote CPU 2 read timed out\r?\n"
    view, repairs = re.subn(pattern, "", raw)
    assert repairs <= 1
    rows = []
    for line in view.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["object_view"] == index // 18 + 1
        assert row["action"] == (index // 6) % 3 and row["task_view"] == 3 - row["object_view"]
        install = row["action"] < 2
        assert row["source_errno"] == 9 and row["initial_readers"] == 1
        for prefix in ("first", "second"):
            assert all(row[prefix + k] == 1 for k in ("_bytes", "_readers", "_readable"))
            assert row[prefix + "_fd_flags"] == (1 if install else -1)
            assert row[prefix + "_view"] == (row["object_view"] if install else 0)
            assert row[prefix + "_truncated"] == int(not install)
            assert row[prefix + "_msg_flags"] == (1 << 30) | (0 if install else 8)
            assert row[prefix + "_peek_ns"] > 0
            assert (row[prefix + "_fd"] >= 0) if install else row[prefix + "_fd"] == -1
        assert not install or row["first_fd"] != row["second_fd"]
        consumed = row["action"] == 1
        assert row["consumed_bytes"] == row["consumed_truncated"] == int(consumed)
        assert row["empty_errno"] == (11 if consumed else 0)
        assert row["after_queue_readers"] == row["after_first_readers"] == row["held_readers"] == int(install)
        assert row["data_first_bytes"] == row["data_second_bytes"] == (32 if install else 0)
        assert row["final_entries"] == 2 * int(install)
        assert not any(row[k] for k in (
            "consumed_readable", "after_queue_entries", "after_queue_active", "data_first_bad", "data_second_bad",
            "final_readers", "final_interrupts", "release_waiters", "release_registered", "release_active"))
        assert all(row[k] > 0 for k in ("discard_ns", "close_to_release_observed_ns"))
        assert all((row[k] > 0) == install for k in ("read_first_ns", "read_second_ns", "first_close_ns", "hold_ns", "last_close_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 36
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)} columns, {args.csv.stat().st_size} bytes")
    print(f"Parsing view rejoined fragments across {repairs} exact clock diagnostic; raw unchanged.")


if __name__ == "__main__":
    main()
