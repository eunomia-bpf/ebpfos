#!/usr/bin/env python3
"""Extract mapped reader ownership during native socket-cycle collection."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index first_view second_view selected_index last_receiver prefault task_view selected_view mmap_ns prefault_ns prefault_bad before_queue_readers before_queue_vmas before_queue_faults root_trigger_ns root_return_wait_ns root_gc_returns root_hold_ns root_first_readers root_second_readers root_vmas root_faults last_close_ns collect_trigger_ns collect_observed_ns collect_polls return_observed_with_peer_alive collect_return_wait_ns collector_returns collector_total_ns collector_last_ns collector_missed after_collect_first_readers after_collect_second_readers after_collect_vmas after_collect_faults initial_bad touch_ns after_touch_vmas after_touch_faults after_touch_fault_view store_ns update_read_ns update_bad hold_ns held_readers held_vmas held_faults held_stores held_bad unmap_ns final_first_readers final_second_readers final_first_vmas final_second_vmas final_first_faults final_second_faults final_first_stores final_second_stores final_first_release_vmas final_second_release_vmas'.split()
TOTALS = "created freed live wrong_layout reads writes sleeping_reads entries interrupted_waits reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores".split()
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
    assert totals == dict(zip(TOTALS, (64, 64, 0, 0, 0, 0, 0, 0, 0, 64, 0, 32, 32, 32, 32)))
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
        selected = (index // 8) % 2
        prefault = (index // 2) % 2
        assert row["selected_index"] == selected and row["last_receiver"] == (index // 4) % 2
        assert row["prefault"] == prefault
        assert row["selected_view"] == row["second_view" if selected else "first_view"]
        assert row["task_view"] == 3 - row["selected_view"]
        assert row["before_queue_readers"] == row["before_queue_vmas"] == 1
        assert row["before_queue_faults"] == row["root_faults"] == row["after_collect_faults"] == prefault
        assert (row["prefault_ns"] > 0) if prefault else row["prefault_ns"] == 0
        assert row["root_first_readers"] == row["root_second_readers"] == 1 and row["root_gc_returns"] >= 1
        assert row["root_vmas"] == row["after_collect_vmas"] == 1
        assert row["collector_returns"] >= 1 and row["collector_total_ns"] > 0
        assert row["return_observed_with_peer_alive"] in (0, 1)
        for i, prefix in enumerate(("first", "second")):
            assert row["after_collect_" + prefix + "_readers"] == int(i == selected)
            assert row["final_" + prefix + "_readers"] == row["final_" + prefix + "_vmas"] == 0
            assert row["final_" + prefix + "_faults"] == row["final_" + prefix + "_stores"] == int(i == selected)
            assert row["final_" + prefix + "_release_vmas"] == 0
        assert row["after_touch_vmas"] == row["after_touch_faults"] == 1
        assert row["after_touch_fault_view"] == row["selected_view"]
        assert row["held_readers"] == row["held_vmas"] == row["held_faults"] == row["held_stores"] == 1
        assert row["prefault_bad"] == row["initial_bad"] == row["update_bad"] == row["held_bad"] == row["collector_missed"] == 0
        assert all(row[k] > 0 for k in ("mmap_ns", "root_trigger_ns", "root_return_wait_ns", "root_hold_ns", "last_close_ns", "collect_trigger_ns", "collect_observed_ns", "collect_return_wait_ns", "touch_ns", "store_ns", "update_read_ns", "hold_ns", "unmap_ns"))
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
