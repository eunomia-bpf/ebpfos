#!/usr/bin/env python3
"""Extract short-copy counts, actual buffers and callback lifetimes from KVM."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import struct

FIELDS = "index old_view task_view nozero prefix length wait_ms offset destination_mod8 erms fsrm mid_outside_bad final_outside_bad old_id old_magic old_byte initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages unmapped_readers unmapped_vmas unmapped_opens unmapped_closes unmapped_faults unmapped_fault_view unmapped_stores unmapped_last_close_pgoff unmapped_last_close_pages old_held_readers old_held_vmas old_held_opens old_held_closes old_held_faults old_held_fault_view old_held_stores old_held_last_close_pgoff old_held_last_close_pages hole_failed hole_errno final_hole_failed final_hole_errno unmap_ioctl_ns release_ioctl_ns join_ns copy_ioctl_failed copy_ioctl_errno copy_left reported_copied copy_ns mid_length mid_left mid_original_prefix mid_zero_count mid_sentinel_count final_original_prefix final_zero_count final_sentinel_count original_past_progress original_zeroed changed_bytes final_tail_sentinels mid_word_0 mid_word_1 mid_word_2 mid_word_3 mid_word_4 mid_word_5 mid_word_6 mid_word_7 mid_word_8 mid_word_9 mid_word_10 mid_word_11 mid_word_12 mid_word_13 mid_word_14 mid_word_15 mid_word_16 mid_word_17 mid_word_18 mid_word_19 mid_word_20 mid_word_21 mid_word_22 mid_word_23 final_word_0 final_word_1 final_word_2 final_word_3 final_word_4 final_word_5 final_word_6 final_word_7 final_word_8 final_word_9 final_word_10 final_word_11 final_word_12 final_word_13 final_word_14 final_word_15 final_word_16 final_word_17 final_word_18 final_word_19 final_word_20 final_word_21 final_word_22 final_word_23 old_done_readers old_done_vmas old_done_opens old_done_closes old_done_faults old_done_fault_view old_done_stores old_done_last_close_pgoff old_done_last_close_pages old_gated old_gate_page old_fault_flags old_fault_completed old_close_completed old_pins old_fault_result timer_readers timer_vmas timer_closes timer_completed timer_pins timer_file_refs timer_unmap_done resume_view resume_magic resume_valid resume_readers resume_vmas resume_closes resume_file_refs fault_begin_ns unlock_ns unmap_begin_ns close_ns unmap_end_ns delay_origin_ns wake_ns fault_end_ns old_reader_release_ns unmap_body_ns wake_delay_ns fault_wait_ns old_release_vmas old_release_closes old_copy_done old_unmap_done old_first_faults old_second_faults old_third_faults".split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed gated_faults timer_wakes copy_calls short_copies unmap_calls closes_during_fault pin_gets pin_puts retry_returns".split()


def fields(text, names):
    pairs = re.findall(r"([a-z_][a-z_0-9]*)=(-?\d+)", text)
    assert [key for key, _ in pairs] == names, text
    return {key: int(value) for key, value in pairs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    raw = gzip.decompress((args.run/"console.log.gz").read_bytes()).decode().replace("\r\n", "\n")
    assert "PX1_CLIENT cases=32 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (32, 32, 0, 0, 32, 0, 32, 32, 64, 0, 96, 96, 32, 32, 32, 32, 32, 32, 32, 32, 32)))
    # Three exact recorded row-7 insertions, in a parsing view only.
    # All numeric fragments exist in the unchanged compressed console.
    repairs = (
        ("final_word_9=40[    2.628188] clocksource: Marking clocksource tsc unstable due to inter CPU skew\n08636142", "final_word_9=4008636142"),
        ("final_w[    2.630399] clocksource: CPU0      10526534034 < CPU2      10526534078 (cycles)\nord_10", "final_word_10"),
        ("final_word_10=400863614[    2.632644] tsc: Marking TSC unstable due to clocksource watchdog\n2", "final_word_10=4008636142"),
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
        offset, nozero, prefix = index//4, (index//2)%2, (32 if index%2 else 8)
        length, progress = prefix+64, prefix-offset
        assert [row[k] for k in ("index", "old_view", "task_view", "nozero", "prefix", "length", "wait_ms", "offset", "destination_mod8")] == [index, 1, 2, nozero, prefix, length, 10, offset, offset]
        assert row["erms"] == row["fsrm"] == row["mid_outside_bad"] == row["final_outside_bad"] == 0
        assert [row[k] for k in ("old_id", "old_byte", "old_magic")] == [index+1, 0x21+index, 0x51010000 | (index+1)]
        assert row["copy_left"] == 64+offset and row["reported_copied"] == progress
        assert row["mid_length"] == length and row["mid_left"] == 2**32-1
        buffers = {stage: b"".join(struct.pack("<I", row[f"{stage}_word_{j}"]) for j in range(24)) for stage in ("mid", "final")}
        stored = 8 if prefix == 8 else progress
        mid = bytes([row["old_byte"]])*stored + bytes([238])*(96-stored)
        final = mid if nozero else bytes([row["old_byte"]])*progress + bytes(64+offset) + bytes([238])*(96-length)
        assert buffers["mid"] == mid and buffers["final"] == final
        count = lambda a, value: a.count(value)
        expected_counts = {
            "mid_original_prefix": count(mid[:prefix], row["old_byte"]),
            "mid_zero_count": count(mid[:length], 0),
            "mid_sentinel_count": count(mid[:length], 238),
            "final_original_prefix": count(final[:prefix], row["old_byte"]),
            "final_zero_count": count(final[:length], 0),
            "final_sentinel_count": count(final[:length], 238),
            "original_past_progress": count(final[progress:length], row["old_byte"]),
            "original_zeroed": sum(a == row["old_byte"] and b == 0 for a, b in zip(mid[:length], final[:length])),
            "changed_bytes": sum(a != b for a, b in zip(mid[:length], final[:length])),
            "final_tail_sentinels": count(final[length:], 238),
        }
        assert all(row[k] == value for k, value in expected_counts.items())
        assert row["original_past_progress"] == (offset if nozero and prefix == 8 else 0)
        for stage, readers, vmas, closes, faults in (("initial", 1, 1, 0, 1), ("unmapped", 1, 0, 1, 2), ("old_held", 1, 0, 1, 2), ("old_done", 0, 0, 1, 2)):
            for key, value in (("readers", readers), ("vmas", vmas), ("opens", 1), ("closes", closes), ("faults", faults), ("fault_view", 1), ("stores", 0), ("last_close_pgoff", 0), ("last_close_pages", 3 if closes else 0)):
                assert row[stage+"_"+key] == value
        assert row["hole_failed"] == row["final_hole_failed"] == 1 and row["hole_errno"] == row["final_hole_errno"] == 12
        assert row["copy_ioctl_failed"] == row["copy_ioctl_errno"] == 0
        assert all(row[k] > 0 for k in ("unmap_ioctl_ns", "release_ioctl_ns", "join_ns", "copy_ns"))
        assert [row[k] for k in ("old_gated", "old_gate_page", "old_fault_completed", "old_close_completed", "old_pins", "old_fault_result")] == [1, 1, 2, 1, 0, 1024]
        assert [row[k] for k in ("timer_readers", "timer_vmas", "timer_closes", "timer_completed", "timer_pins", "timer_file_refs", "timer_unmap_done")] == [1, 0, 1, 1, 1, 1, 1]
        assert [row[k] for k in ("resume_view", "resume_magic", "resume_valid", "resume_readers", "resume_vmas", "resume_closes", "resume_file_refs")] == [1, row["old_magic"], 1, 1, 0, 1, 1]
        assert [row[k] for k in ("old_release_vmas", "old_release_closes", "old_copy_done", "old_unmap_done", "old_first_faults", "old_second_faults", "old_third_faults")] == [0, 1, 1, 1, 1, 1, 0]
        assert row["fault_begin_ns"] <= row["unlock_ns"] <= row["unmap_begin_ns"] <= row["close_ns"] <= row["unmap_end_ns"] <= row["delay_origin_ns"] < row["wake_ns"] <= row["fault_end_ns"] <= row["old_reader_release_ns"]
        for stem, end, begin in (("unmap_body", "unmap_end", "unmap_begin"), ("wake_delay", "wake", "delay_origin"), ("fault_wait", "fault_end", "fault_begin")):
            assert row[stem+"_ns"] == row[end+"_ns"]-row[begin+"_ns"] > 0
        assert row["old_fault_flags"] == 2580
        row.update({"run_"+k: v for k, v in totals.items()})
        rows.append(row)
    assert len(rows) == 32
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS+["run_"+k for k in TOTALS], lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
