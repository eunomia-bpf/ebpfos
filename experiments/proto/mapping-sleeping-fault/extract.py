#!/usr/bin/env python3
"""Extract native KVM sleeping-fault and unmap ordering, keeping raw unchanged."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = "index layout task_view prefault page wait_ms repeat prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages read_failed read_errno read_value read_ns unmap_rc unmap_ioctl_ns unmap_body_ns wake_delay_ns fault_wait_ns fault_flags gated gate_page fault_completed close_completed timer_readers timer_vmas timer_closes timer_completed fault_begin_ns unmap_begin_ns wake_ns fault_end_ns close_ns unmap_end_ns mincore_failed mincore_errno final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes read_done unmap_done first_page_faults second_page_faults third_page_faults".split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed gated_faults timer_wakes read_calls read_errors unmap_calls early_closes".split()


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
    expected = dict(zip(TOTALS, (32, 32, 0, 0, 32, 0, 32, 32, 64, 0, 96, 96, 16, 16, 32, 0, 32, 0)))
    # A cold get_user may safely fail if unmap wins before its instruction retries.
    expected["read_errors"] = totals["read_errors"]
    assert totals == expected and 0 <= totals["read_errors"] <= 16
    # Join only this recorded watchdog split in a parsing view. Both pieces,
    # including every value, are present in raw; the raw console stays intact.
    broken = "sec[    2.420817] clocksource: Watchdog remote CPU 3 read timed out\nond_page_faults=1"
    if broken in raw:
        assert raw.count(broken) == 1
        raw = raw.replace(broken, "second_page_faults=1")
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        layout, prefault = index // 16 + 1, (index // 8) % 2
        page, wait_ms, repeat = (2 if (index // 4) % 2 else 0), (40 if (index // 2) % 2 else 10), index % 2
        assert [row[k] for k in ("index", "layout", "task_view", "prefault", "page", "wait_ms", "repeat")] == [index, layout, 3-layout, prefault, page, wait_ms, repeat]
        faults = 3 if prefault else 1
        for prefix, readers, vmas, closes, count in (("initial", 1, 1, 0, prefault*3), ("final", 0, 0, 1, faults)):
            for key, value in (("readers", readers), ("vmas", vmas), ("opens", 1), ("closes", closes), ("faults", count), ("fault_view", layout if count else 0), ("stores", 0), ("last_close_pgoff", 0), ("last_close_pages", 3 if closes else 0)):
                assert row[prefix+"_"+key] == value
        assert row["prefault_bad"] == 0 and (row["prefault_ns"] > 0 if prefault else row["prefault_ns"] == 0)
        assert (row["read_failed"], row["read_errno"]) in ((0, 0), (1, 14))
        assert not (prefault and row["read_failed"])
        if not row["read_failed"]:
            assert row["read_value"] == (0x1122aabb if layout == 1 else 0x3344aabb)
        assert row["unmap_rc"] == 0 and row["read_ns"] > 0 and row["unmap_ioctl_ns"] > 0
        assert row["fault_completed"] == row["close_completed"] == faults
        assert row["read_done"] == row["unmap_done"] == row["release_closes"] == 1 and row["release_vmas"] == 0
        assert row["mincore_failed"] == 1 and row["mincore_errno"] == 12
        for p, key in enumerate(("first_page_faults", "second_page_faults", "third_page_faults")):
            assert row[key] == int(prefault or p == page)
        begin, end = row["unmap_begin_ns"], row["unmap_end_ns"]
        assert begin <= row["close_ns"] <= end
        assert row["unmap_body_ns"] == end-begin > 0
        if not prefault:
            assert row["gated"] == 1 and row["gate_page"] == page
            assert [row[k] for k in ("timer_readers", "timer_vmas", "timer_closes", "timer_completed")] == [1, 1, 0, 0]
            assert row["fault_begin_ns"] <= begin < row["wake_ns"] <= row["fault_end_ns"] <= row["close_ns"]
            assert row["wake_delay_ns"] == row["wake_ns"]-begin > 0
            assert row["fault_wait_ns"] == row["fault_end_ns"]-row["fault_begin_ns"] > 0
            # This fixture deliberately uses the kernel-mode mmap-lock path.
            assert row["fault_flags"] & ((1 << 6) | (1 << 12)) == 0
        else:
            assert all(row[k] == 0 for k in ("gated", "fault_flags", "gate_page", "timer_readers", "timer_vmas", "timer_closes", "timer_completed", "fault_begin_ns", "wake_ns", "fault_end_ns", "wake_delay_ns", "fault_wait_ns"))
        row.update({"run_"+k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 32 and sum(row["read_failed"] for row in rows) == totals["read_errors"]
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS+["run_"+k for k in TOTALS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
