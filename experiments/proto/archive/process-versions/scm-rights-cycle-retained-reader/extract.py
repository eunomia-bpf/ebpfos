#!/usr/bin/env python3
"""Extract external reader ownership during native socket-cycle collection."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index first_view second_view kept_index last_receiver task_view kept_view kept_fd kept_flags root_trigger_ns root_return_wait_ns root_gc_returns root_hold_ns root_first_readers root_second_readers last_close_ns collect_trigger_ns collect_observed_ns collect_polls return_observed_with_peer_alive collect_return_wait_ns collector_returns collector_total_ns collector_last_ns collector_missed after_collect_first_readers after_collect_second_readers after_collect_first_entries after_collect_second_entries after_collect_kept_flags after_collect_kept_view data_bytes data_bad read_ns after_read_first_readers after_read_second_readers hold_ns held_first_readers held_second_readers held_first_entries held_second_entries kept_close_ns final_first_readers final_second_readers final_first_entries final_second_entries".split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits reader_releases dirty_releases".split()
GC_TOTALS = "started finished total_ns missed".split()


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
    assert "PX1_CLIENT cases=32 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    gc_summaries = [line.split("PX1_GC ", 1)[1] for line in raw.splitlines() if "PX1_GC " in line]
    assert len(summaries) == len(gc_summaries) == 1
    totals, gc_totals = fields(summaries[0], TOTALS), fields(gc_summaries[0], GC_TOTALS)
    assert totals == dict(zip(TOTALS, (64, 64, 0, 0, 32, 32, 0, 32, 0, 64, 0)))
    assert gc_totals["started"] == gc_totals["finished"] and gc_totals["finished"] >= 32
    assert gc_totals["missed"] == 0 and gc_totals["total_ns"] > 0
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["first_view"] == index // 16 + 1
        assert row["second_view"] == 3 - row["first_view"]
        kept = (index // 8) % 2
        assert row["kept_index"] == kept and row["last_receiver"] == (index // 4) % 2
        assert row["kept_view"] == row["second_view" if kept else "first_view"]
        assert row["task_view"] == 3 - row["kept_view"]
        assert row["kept_fd"] >= 0 and row["kept_flags"] == row["after_collect_kept_flags"] == 1
        assert row["after_collect_kept_view"] == row["kept_view"]
        assert row["root_first_readers"] == row["root_second_readers"] == 1 and row["root_gc_returns"] >= 1
        assert row["collector_returns"] >= 1 and row["collector_total_ns"] > 0
        assert row["return_observed_with_peer_alive"] in (0, 1)
        for i, prefix in enumerate(("first", "second")):
            for stage in ("after_collect", "after_read", "held"):
                assert row[stage + "_" + prefix + "_readers"] == int(i == kept)
            assert row["after_collect_" + prefix + "_entries"] == 0
            assert row["held_" + prefix + "_entries"] == row["final_" + prefix + "_entries"] == int(i == kept)
            assert row["final_" + prefix + "_readers"] == 0
        assert row["data_bytes"] == 32 and row["data_bad"] == row["collector_missed"] == 0
        assert all(row[k] > 0 for k in ("root_trigger_ns", "root_return_wait_ns", "root_hold_ns", "last_close_ns", "collect_trigger_ns", "collect_observed_ns", "collect_return_wait_ns", "read_ns", "hold_ns", "kept_close_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        row.update({"run_gc_" + k: v for k, v in gc_totals.items()})
        rows.append(row)
    assert len(rows) == 32
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS] + ["run_gc_" + k for k in GC_TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)+len(GC_TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
