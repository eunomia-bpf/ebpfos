#!/usr/bin/env python3
"""Extract two entered reads sharing one reader during native socket-cycle collection."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index first_view second_view selected_index last_receiver first_finish repeat task_view selected_view first_tid second_tid initial_readers initial_entries initial_active initial_waiters initial_registered closed_readers closed_active closed_waiters root_trigger_ns root_return_wait_ns root_gc_returns root_hold_ns root_first_readers root_second_readers last_close_ns collect_trigger_ns collect_observed_ns collect_polls return_observed_with_peer_alive collect_return_wait_ns collector_returns collector_total_ns collector_last_ns collector_missed after_collect_first_readers after_collect_second_readers after_collect_entries after_collect_active after_collect_waiters after_collect_registered hold_ns held_active held_waiters winner first_rc first_errno first_bad first_read_elapsed_ns first_wake_to_return_ns mid_readers mid_entries mid_active mid_waiters mid_registered mid_interrupts mid_hold_ns mid_held_readers mid_held_entries mid_held_active mid_held_waiters mid_held_registered second_rc second_errno second_bad second_read_elapsed_ns second_wake_to_return_ns signals final_first_readers final_second_readers final_first_entries final_second_entries final_interrupts final_last_interrupt'.split()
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
    assert totals == dict(zip(TOTALS, (64, 64, 0, 0, 48, 48, 48, 64, 16, 64, 0)))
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
        finish = (index // 2) % 2
        assert row["selected_index"] == selected and row["last_receiver"] == (index // 4) % 2
        assert row["first_finish"] == finish and row["repeat"] == index % 2
        assert row["first_tid"] > 0 and row["second_tid"] > 0 and row["first_tid"] != row["second_tid"]
        assert row["selected_view"] == row["second_view" if selected else "first_view"]
        assert row["task_view"] == 3 - row["selected_view"]
        assert row["initial_readers"] == row["initial_registered"] == row["closed_readers"] == 1
        assert all(row[k] == 2 for k in ("initial_entries", "initial_active", "initial_waiters", "closed_active", "closed_waiters"))
        assert row["root_first_readers"] == row["root_second_readers"] == 1 and row["root_gc_returns"] >= 1
        assert row["collector_returns"] >= 1 and row["collector_total_ns"] > 0
        assert row["return_observed_with_peer_alive"] in (0, 1)
        for i, prefix in enumerate(("first", "second")):
            assert row["after_collect_" + prefix + "_readers"] == int(i == selected)
            assert row["final_" + prefix + "_entries"] == 2 * int(i == selected)
            assert row["final_" + prefix + "_readers"] == 0
        assert all(row[k] == 2 for k in ("after_collect_entries", "after_collect_active", "after_collect_waiters", "held_active", "held_waiters"))
        assert row["after_collect_registered"] == 1
        assert all(row[stage + "_" + key] == (2 if key == "entries" else 1)
                   for stage in ("mid", "mid_held") for key in ("readers", "entries", "active", "waiters", "registered"))
        assert row["winner"] in (0, 1)
        if finish:
            assert row["winner"] == row["repeat"]
        assert row["first_rc"] == (-1 if finish else 32) and row["first_errno"] == (4 if finish else 0)
        assert row["second_rc"] == 32 and row["second_errno"] == 0
        assert row["signals"] == row["mid_interrupts"] == row["final_interrupts"] == finish
        assert row["final_last_interrupt"] == (-512 if finish else 0)
        assert row["first_bad"] == row["second_bad"] == row["collector_missed"] == 0
        assert all(row[k] > 0 for k in ("root_trigger_ns", "root_return_wait_ns", "root_hold_ns", "last_close_ns", "collect_trigger_ns", "collect_observed_ns", "collect_return_wait_ns", "hold_ns", "mid_hold_ns", "first_read_elapsed_ns", "second_read_elapsed_ns", "first_wake_to_return_ns", "second_wake_to_return_ns"))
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
