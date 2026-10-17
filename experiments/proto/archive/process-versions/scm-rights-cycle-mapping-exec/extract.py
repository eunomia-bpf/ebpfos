#!/usr/bin/env python3
"""Extract inherited mapping ownership across successful and failed exec."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index first_view second_view selected_index last_receiver child_prefault outcome task_view selected_view mmap_ns before_queue_readers before_queue_vmas before_queue_faults root_trigger_ns root_return_wait_ns root_gc_returns root_hold_ns root_first_readers root_second_readers last_close_ns fork_ns ready_wait_ns inherited_readers inherited_vmas inherited_faults collect_trigger_ns collect_observed_ns collect_polls return_observed_with_peer_alive collect_return_wait_ns collector_returns collector_total_ns collector_last_ns collector_missed after_collect_first_readers after_collect_second_readers after_collect_vmas after_collect_faults parent_unmap_ns parent_gone_readers parent_gone_vmas parent_gone_faults child_prefault_ns child_prefault_bad before_exec_readers before_exec_vmas before_exec_faults exec_returned exec_errno exec_report_elapsed_ns trigger_to_exec_report_ns after_exec_readers after_exec_vmas after_exec_faults after_exec_release_vmas held_ns held_readers held_vmas held_faults child_initial_bad child_touch_ns after_touch_vmas after_touch_faults after_touch_fault_view store_ns child_update_ns child_update_bad child_unmap_ns child_unmap_bad reap_ns child_exit final_first_readers final_second_readers final_first_vmas final_second_vmas final_first_faults final_second_faults final_first_stores final_second_stores final_first_release_vmas final_second_release_vmas'.split()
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
    assert "PX1_CLIENT cases=48 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    gc_summaries = [line.split("PX1_GC ", 1)[1] for line in raw.splitlines() if "PX1_GC " in line]
    assert len(summaries) == len(gc_summaries) == 1
    totals, gc_totals = fields(summaries[0], TOTALS), fields(gc_summaries[0], GC_TOTALS)
    assert totals == dict(zip(TOTALS, (96, 96, 0, 0, 0, 0, 0, 0, 0, 96, 0, 96, 96, 40, 32)))
    assert gc_totals["started"] == gc_totals["finished"] and gc_totals["finished"] >= 48
    assert gc_totals["missed"] == 0 and gc_totals["total_ns"] > 0
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        assert row["index"] == index and row["first_view"] == index // 24 + 1
        assert row["second_view"] == 3 - row["first_view"]
        selected = (index // 12) % 2
        prefault = (index // 6) % 2
        outcome = (index // 2) % 3
        retained = int(outcome != 0)
        assert row["selected_index"] == selected and row["last_receiver"] == index % 2
        assert row["child_prefault"] == prefault and row["outcome"] == outcome
        assert row["selected_view"] == row["second_view" if selected else "first_view"]
        assert row["task_view"] == 3 - row["selected_view"]
        assert row["before_queue_readers"] == row["before_queue_vmas"] == 1
        assert row["before_queue_faults"] == row["inherited_faults"] == row["after_collect_faults"] == row["parent_gone_faults"] == 0
        assert row["root_first_readers"] == row["root_second_readers"] == 1 and row["root_gc_returns"] >= 1
        assert row["inherited_readers"] == 1 and row["inherited_vmas"] == row["after_collect_vmas"] == 2
        assert row["parent_gone_readers"] == row["parent_gone_vmas"] == row["before_exec_readers"] == row["before_exec_vmas"] == 1
        assert row["before_exec_faults"] == row["after_exec_faults"] == row["held_faults"] == prefault
        assert (row["child_prefault_ns"] > 0) if prefault else row["child_prefault_ns"] == 0
        assert row["exec_returned"] == retained and row["exec_errno"] == (0, 2, 8)[outcome]
        assert row["after_exec_readers"] == row["after_exec_vmas"] == row["held_readers"] == row["held_vmas"] == row["after_touch_vmas"] == retained
        assert row["after_touch_faults"] == (1 if retained else prefault)
        assert row["after_touch_fault_view"] == (row["selected_view"] if retained or prefault else 0)
        assert row["collector_returns"] >= 1 and row["collector_total_ns"] > 0
        assert row["return_observed_with_peer_alive"] in (0, 1)
        for i, prefix in enumerate(("first", "second")):
            assert row["after_collect_" + prefix + "_readers"] == int(i == selected)
            assert row["final_" + prefix + "_readers"] == row["final_" + prefix + "_vmas"] == 0
            assert row["final_" + prefix + "_faults"] == ((1 if retained else prefault) if i == selected else 0)
            assert row["final_" + prefix + "_stores"] == int(i == selected and retained)
            assert row["final_" + prefix + "_release_vmas"] == 0
        assert all(row[k] == 0 for k in ("child_prefault_bad", "child_initial_bad", "child_update_bad", "child_unmap_bad", "child_exit", "collector_missed", "after_exec_release_vmas"))
        assert all(row[k] > 0 for k in ("mmap_ns", "root_trigger_ns", "root_return_wait_ns", "root_hold_ns", "last_close_ns", "fork_ns", "ready_wait_ns", "collect_trigger_ns", "collect_observed_ns", "collect_return_wait_ns", "parent_unmap_ns", "exec_report_elapsed_ns", "trigger_to_exec_report_ns", "held_ns", "reap_ns"))
        assert all((row[k] > 0) if retained else row[k] == 0 for k in ("child_touch_ns", "store_ns", "child_update_ns", "child_unmap_ns"))
        row.update({"run_" + k: v for k, v in totals.items()})
        row.update({"run_gc_" + k: v for k, v in gc_totals.items()})
        rows.append(row)
    assert len(rows) == 48
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS + ["run_" + k for k in TOTALS] + ["run_gc_" + k for k in GC_TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(FIELDS)+len(TOTALS)+len(GC_TOTALS)} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
