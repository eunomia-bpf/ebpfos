#!/usr/bin/env python3
"""Extract native KVM address reuse during pinned-file retry faults."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index old_view new_view task_view different prefault page wait_ms old_id new_id old_magic new_magic expected_word initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages unmapped_readers unmapped_vmas unmapped_opens unmapped_closes unmapped_faults unmapped_fault_view unmapped_stores unmapped_last_close_pgoff unmapped_last_close_pages old_held_readers old_held_vmas old_held_opens old_held_closes old_held_faults old_held_fault_view old_held_stores old_held_last_close_pgoff old_held_last_close_pages ready_readers ready_vmas ready_opens ready_closes ready_faults ready_fault_view ready_stores ready_last_close_pgoff ready_last_close_pages hole_failed hole_errno unmap_ioctl_ns remap_ns prefault_bad prefault_ns release_ioctl_ns join_ns read_failed read_errno read_value read_ns old_done_readers old_done_vmas old_done_opens old_done_closes old_done_faults old_done_fault_view old_done_stores old_done_last_close_pgoff old_done_last_close_pages new_done_readers new_done_vmas new_done_opens new_done_closes new_done_faults new_done_fault_view new_done_stores new_done_last_close_pgoff new_done_last_close_pages new_final_readers new_final_vmas new_final_opens new_final_closes new_final_faults new_final_fault_view new_final_stores new_final_last_close_pgoff new_final_last_close_pages old_gated old_gate_page old_fault_flags old_fault_completed old_close_completed old_pins old_fault_result timer_readers timer_vmas timer_closes timer_completed timer_pins timer_file_refs timer_unmap_done resume_view resume_magic resume_valid resume_readers resume_vmas resume_closes resume_file_refs new_fault_completed new_gated new_last_fault_flags new_last_fault_ns ready_last_fault_ns fault_begin_ns unlock_ns unmap_begin_ns close_ns unmap_end_ns delay_origin_ns wake_ns fault_end_ns old_reader_release_ns unmap_body_ns wake_delay_ns fault_wait_ns new_unmap_ns new_close_ns new_reader_release_ns new_close_completed old_release_vmas old_release_closes new_release_vmas new_release_closes old_read_done old_unmap_done new_read_done old_first_faults old_second_faults old_third_faults new_first_faults new_second_faults new_third_faults".split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed gated_faults timer_wakes read_calls read_errors unmap_calls closes_during_fault pin_gets pin_puts retry_returns".split()


def fields(text, names):
    pairs = re.findall(r"([a-z_]+)=(-?\d+)", text)
    assert [key for key, _ in pairs] == names, text
    return {key: int(value) for key, value in pairs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run / "console.log.gz").read_bytes()).decode().replace("\r\n", "\n")
    assert "PX1_CLIENT cases=32 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (64, 64, 0, 0, 64, 0, 64, 64, 96, 0, 192, 192, 32, 32, 32, 0, 32, 32, 32, 32, 32)))
    # Join only the three recorded row-7 splits, in this parsing view.
    # Every fragment/value exists in raw; the complete diagnostics stay there.
    repairs = (
        ("ne[    2.634284] clocksource: Marking clocksource tsc unstable due to inter CPU skew\nw_final_vmas=0", "new_final_vmas=0"),
        (" n[    2.636666] clocksource: CPU0      13042654387 < CPU2      13042654519 (cycles)\new_final_opens=1", " new_final_opens=1"),
        ("new_final_opens=1[    2.639211] tsc: Marking TSC unstable due to clocksource watchdog\n new_final_closes=1", "new_final_opens=1 new_final_closes=1"),
    )
    for broken, joined in repairs:
        if broken in raw:
            assert raw.count(broken) == 1
            raw = raw.replace(broken, joined)
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        old_view, different, prefault = index//16+1, (index//8)%2, (index//4)%2
        new_view = 3-old_view if different else old_view
        page, wait_ms = (2 if (index//2)%2 else 0), (40 if index%2 else 10)
        assert [row[k] for k in ("index", "old_view", "new_view", "task_view", "different", "prefault", "page", "wait_ms")] == [index, old_view, new_view, 3-old_view, different, prefault, page, wait_ms]
        old_magic = 0x51000000 | (old_view << 16) | (2*index+1)
        new_magic = 0x51000000 | (new_view << 16) | (2*index+2)
        expected = 0x01010101*(0x40+new_view+page) if different else new_magic
        assert [row[k] for k in ("old_id", "new_id", "old_magic", "new_magic", "expected_word")] == [2*index+1, 2*index+2, old_magic, new_magic, expected]
        assert expected != old_magic and row["read_value"] == expected
        new_faults = 3 if prefault else 1
        stages = (("initial", old_view, 1, 1, 0, 0), ("unmapped", old_view, 1, 0, 1, 1),
                  ("old_held", old_view, 1, 0, 1, 1), ("ready", new_view, 1, 1, 0, prefault*3),
                  ("old_done", old_view, 0, 0, 1, 1), ("new_done", new_view, 1, 1, 0, new_faults),
                  ("new_final", new_view, 0, 0, 1, new_faults))
        for prefix, view, readers, vmas, closes, faults in stages:
            for key, value in (("readers", readers), ("vmas", vmas), ("opens", 1), ("closes", closes), ("faults", faults), ("fault_view", view if faults else 0), ("stores", 0), ("last_close_pgoff", 0), ("last_close_pages", 3 if closes else 0)):
                assert row[prefix+"_"+key] == value
        assert row["hole_failed"] == 1 and row["hole_errno"] == 12
        assert row["read_failed"] == row["read_errno"] == row["prefault_bad"] == 0
        assert row["prefault_ns"] > 0 if prefault else row["prefault_ns"] == 0
        assert all(row[k] > 0 for k in ("unmap_ioctl_ns", "remap_ns", "release_ioctl_ns", "join_ns", "read_ns", "new_unmap_ns"))
        assert [row[k] for k in ("old_gated", "old_gate_page", "old_fault_completed", "old_close_completed", "old_pins", "old_fault_result")] == [1, page, 1, 0, 0, 1024]
        assert [row[k] for k in ("timer_readers", "timer_vmas", "timer_closes", "timer_completed", "timer_pins", "timer_file_refs", "timer_unmap_done")] == [1, 0, 1, 0, 1, 1, 1]
        assert [row[k] for k in ("resume_view", "resume_magic", "resume_valid", "resume_readers", "resume_vmas", "resume_closes", "resume_file_refs")] == [old_view, old_magic, 1, 1, 0, 1, 1]
        assert row["new_fault_completed"] == row["new_close_completed"] == new_faults and row["new_gated"] == 0
        assert [row[k] for k in ("old_release_vmas", "old_release_closes", "new_release_vmas", "new_release_closes", "old_read_done", "old_unmap_done", "new_read_done")] == [0, 1, 0, 1, 1, 1, 0]
        for p, key in enumerate(("first", "second", "third")):
            assert row["old_"+key+"_faults"] == int(p == page)
            assert row["new_"+key+"_faults"] == int(prefault or p == page)
        assert row["fault_begin_ns"] <= row["unlock_ns"] <= row["unmap_begin_ns"] <= row["close_ns"] <= row["unmap_end_ns"] <= row["delay_origin_ns"] < row["wake_ns"] <= row["fault_end_ns"] <= row["old_reader_release_ns"]
        assert row["new_close_ns"] >= row["fault_end_ns"] and row["new_reader_release_ns"] >= row["new_close_ns"]
        assert row["unmap_body_ns"] == row["unmap_end_ns"]-row["unmap_begin_ns"] > 0
        assert row["wake_delay_ns"] == row["wake_ns"]-row["delay_origin_ns"] > 0
        assert row["fault_wait_ns"] == row["fault_end_ns"]-row["fault_begin_ns"] > 0
        assert row["old_fault_flags"] & ((1 << 6) | (1 << 12) | (1 << 5)) == 0
        if prefault:
            assert row["new_last_fault_ns"] == row["ready_last_fault_ns"] <= row["delay_origin_ns"]
        else:
            assert row["ready_last_fault_ns"] == 0 and row["new_last_fault_ns"] >= row["fault_end_ns"]
            assert row["new_last_fault_flags"] & (1 << 5) and not (row["new_last_fault_flags"] & ((1 << 6) | (1 << 12)))
        row.update({"run_"+k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 32
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS+["run_"+k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
