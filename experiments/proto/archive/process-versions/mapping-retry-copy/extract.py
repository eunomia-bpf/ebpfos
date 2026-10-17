#!/usr/bin/env python3
"""Extract actual native bulk-copy buffers and lifetime observations from KVM."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import struct

FIELDS = "index old_view new_view task_view different prefault prefix length wait_ms old_id new_id old_magic new_magic old_byte new_byte initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages unmapped_readers unmapped_vmas unmapped_opens unmapped_closes unmapped_faults unmapped_fault_view unmapped_stores unmapped_last_close_pgoff unmapped_last_close_pages old_held_readers old_held_vmas old_held_opens old_held_closes old_held_faults old_held_fault_view old_held_stores old_held_last_close_pgoff old_held_last_close_pages ready_readers ready_vmas ready_opens ready_closes ready_faults ready_fault_view ready_stores ready_last_close_pgoff ready_last_close_pages hole_failed hole_errno unmap_ioctl_ns remap_ns prefault_bad prefault_ns release_ioctl_ns join_ns copy_failed copy_errno copy_left copy_ns mid_length mid_left mid_prefix_bad mid_suffix_bad mixed_bad all_old_bad all_new_bad final_prefix_bad final_suffix_bad final_tail_bad mid_word_0 mid_word_1 mid_word_2 mid_word_3 mid_word_4 mid_word_5 mid_word_6 mid_word_7 mid_word_8 mid_word_9 mid_word_10 mid_word_11 mid_word_12 mid_word_13 mid_word_14 mid_word_15 mid_word_16 mid_word_17 mid_word_18 mid_word_19 mid_word_20 mid_word_21 mid_word_22 mid_word_23 final_word_0 final_word_1 final_word_2 final_word_3 final_word_4 final_word_5 final_word_6 final_word_7 final_word_8 final_word_9 final_word_10 final_word_11 final_word_12 final_word_13 final_word_14 final_word_15 final_word_16 final_word_17 final_word_18 final_word_19 final_word_20 final_word_21 final_word_22 final_word_23 old_done_readers old_done_vmas old_done_opens old_done_closes old_done_faults old_done_fault_view old_done_stores old_done_last_close_pgoff old_done_last_close_pages new_done_readers new_done_vmas new_done_opens new_done_closes new_done_faults new_done_fault_view new_done_stores new_done_last_close_pgoff new_done_last_close_pages new_final_readers new_final_vmas new_final_opens new_final_closes new_final_faults new_final_fault_view new_final_stores new_final_last_close_pgoff new_final_last_close_pages old_gated old_gate_page old_fault_flags old_fault_completed old_close_completed old_pins old_fault_result timer_readers timer_vmas timer_closes timer_completed timer_pins timer_file_refs timer_unmap_done resume_view resume_magic resume_valid resume_readers resume_vmas resume_closes resume_file_refs new_fault_completed new_gated new_last_fault_flags new_last_fault_ns ready_last_fault_ns fault_begin_ns unlock_ns unmap_begin_ns close_ns unmap_end_ns delay_origin_ns wake_ns fault_end_ns old_reader_release_ns unmap_body_ns wake_delay_ns fault_wait_ns new_unmap_ns new_close_ns new_reader_release_ns new_close_completed old_release_vmas old_release_closes new_release_vmas new_release_closes old_copy_done old_unmap_done new_copy_done old_first_faults old_second_faults old_third_faults new_first_faults new_second_faults new_third_faults".split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed gated_faults timer_wakes copy_calls short_copies unmap_calls closes_during_fault pin_gets pin_puts retry_returns".split()


def fields(text, names):
    pairs = re.findall(r"([a-z_][a-z_0-9]*)=(-?\d+)", text)
    assert [key for key, _ in pairs] == names, text
    return {key: int(value) for key, value in pairs}


def expected(row, prefix):
    length = row["length"]
    out = bytearray([238]*96)
    out[:row["prefix"]] = bytes([row[prefix+"_byte"]])*row["prefix"]
    out[row["prefix"]:length] = bytes([row[prefix+"_byte"]+1])*64
    view = row[prefix+"_view"]
    offsets = (0, 4, 8) if view == 1 else (40, 36, 32)
    for offset, value in zip(offsets, (row[prefix+"_magic"], view, 1)):
        struct.pack_into("<I", out, row["prefix"]+offset, value)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--failure", action="store_true")
    args = parser.parse_args()
    raw = gzip.decompress((args.run/"console.log.gz").read_bytes()).decode().replace("\r\n", "\n")
    if args.failure:
        # No object/buffer row was printed before the assertion. Do not infer one.
        failed = re.findall(r"PX1_FAIL stage=([a-z-]+) errno=(\d+)", raw)
        exited = re.findall(r"PX1_EXIT=(\d+)", raw)
        assert failed == [("cold-retry-calls-new-method", "9")] and exited == ["1"]
        assert "PX1_ROW " not in raw and "PX1_RESULT " not in raw
        row = dict(run=args.run.name, status="fixture_assertion_failed", completed_rows=0,
                   fail_stage=failed[0][0], fail_errno=int(failed[0][1]), exit_status=int(exited[0]),
                   module_summary_count=0, warning_count=raw.count("WARNING:"), oops_count=raw.count("Oops:"),
                   bug_count=raw.count("kernel BUG"))
        with args.csv.open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=list(row), lineterminator="\n")
            writer.writeheader(); writer.writerow(row)
        print(f"Extracted failed attempt: {args.csv.stat().st_size} bytes")
        return
    assert "PX1_CLIENT cases=32 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (64, 64, 0, 0, 64, 0, 64, 64, 144, 0, 192, 192, 32, 32, 32, 0, 32, 32, 32, 32, 32)))
    # One row-20 split by an actual stack-depth diagnostic. Keep raw untouched;
    # join only the observed byte sequence in the parsing view.
    broken = "final_word_22=4008636142 [    4.453948] px1-a (95) used greatest stack depth: 13752 bytes left\nfinal_word_23=4008636142"
    if broken in raw:
        assert raw.count(broken) == 1
        raw = raw.replace(broken, "final_word_22=4008636142 final_word_23=4008636142")
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        old_view, different, prefault = index//16+1, (index//8)%2, (index//4)%2
        new_view = 3-old_view if different else old_view
        prefix, wait_ms = (32 if (index//2)%2 else 8), (40 if index%2 else 10)
        assert [row[k] for k in ("index", "old_view", "new_view", "task_view", "different", "prefault", "prefix", "length", "wait_ms")] == [index, old_view, new_view, 3-old_view, different, prefault, prefix, prefix+64, wait_ms]
        assert [row[k] for k in ("old_id", "new_id", "old_byte", "new_byte")] == [2*index+1, 2*index+2, 0x21+2*index, 0x22+2*index]
        assert row["old_magic"] == 0x51000000 | (old_view << 16) | row["old_id"]
        assert row["new_magic"] == 0x51000000 | (new_view << 16) | row["new_id"]
        old, new = expected(row, "old"), expected(row, "new")
        buffers = {stage: b"".join(struct.pack("<I", row[f"{stage}_word_{j}"]) for j in range(24)) for stage in ("mid", "final")}
        mid = bytes([row["old_byte"]])*(8 if prefix == 8 else 28)
        mid += bytes([238])*(96-len(mid))
        final = bytearray(new); final[:prefix-4] = old[:prefix-4]
        assert buffers["mid"] == mid and buffers["final"] == final
        mixed = bytearray(new); mixed[:prefix] = old[:prefix]
        bad = lambda a, b: sum(x != y for x, y in zip(a, b))
        assert row["mid_prefix_bad"] == bad(buffers["mid"][:prefix], old[:prefix])
        assert row["mid_suffix_bad"] == bad(buffers["mid"][prefix:], bytes([238])*(96-prefix)) == 0
        for key, wanted in (("mixed_bad", mixed), ("all_old_bad", old), ("all_new_bad", new)):
            assert row[key] == bad(buffers["final"], wanted)
        assert row["mixed_bad"] == row["final_prefix_bad"] == 4
        assert row["final_suffix_bad"] == row["final_tail_bad"] == 0
        assert row["mid_length"] == prefix+64 and row["mid_left"] == 2**32-1
        new_faults = 3 if prefault else 2
        stages = (("initial", old_view, 1, 1, 0, 1), ("unmapped", old_view, 1, 0, 1, 2),
                  ("old_held", old_view, 1, 0, 1, 2), ("ready", new_view, 1, 1, 0, prefault*3),
                  ("old_done", old_view, 0, 0, 1, 2), ("new_done", new_view, 1, 1, 0, new_faults),
                  ("new_final", new_view, 0, 0, 1, new_faults))
        for stage, view, readers, vmas, closes, faults in stages:
            for key, value in (("readers", readers), ("vmas", vmas), ("opens", 1), ("closes", closes), ("faults", faults), ("fault_view", view if faults else 0), ("stores", 0), ("last_close_pgoff", 0), ("last_close_pages", 3 if closes else 0)):
                assert row[stage+"_"+key] == value
        assert row["hole_failed"] == 1 and row["hole_errno"] == 12
        assert row["copy_failed"] == row["copy_errno"] == row["copy_left"] == row["prefault_bad"] == 0
        assert row["prefault_ns"] > 0 if prefault else row["prefault_ns"] == 0
        assert all(row[k] > 0 for k in ("unmap_ioctl_ns", "remap_ns", "release_ioctl_ns", "join_ns", "copy_ns", "new_unmap_ns"))
        assert [row[k] for k in ("old_gated", "old_gate_page", "old_fault_completed", "old_close_completed", "old_pins", "old_fault_result")] == [1, 1, 2, 1, 0, 1024]
        assert [row[k] for k in ("timer_readers", "timer_vmas", "timer_closes", "timer_completed", "timer_pins", "timer_file_refs", "timer_unmap_done")] == [1, 0, 1, 1, 1, 1, 1]
        assert [row[k] for k in ("resume_view", "resume_magic", "resume_valid", "resume_readers", "resume_vmas", "resume_closes", "resume_file_refs")] == [old_view, row["old_magic"], 1, 1, 0, 1, 1]
        assert row["new_fault_completed"] == row["new_close_completed"] == new_faults and row["new_gated"] == 0
        assert [row[k] for k in ("old_release_vmas", "old_release_closes", "new_release_vmas", "new_release_closes", "old_copy_done", "old_unmap_done", "new_copy_done")] == [0, 1, 0, 1, 1, 1, 0]
        for p, name in enumerate(("first", "second", "third")):
            assert row["old_"+name+"_faults"] == int(p < 2)
            assert row["new_"+name+"_faults"] == int(prefault or p < 2)
        assert row["fault_begin_ns"] <= row["unlock_ns"] <= row["unmap_begin_ns"] <= row["close_ns"] <= row["unmap_end_ns"] <= row["delay_origin_ns"] < row["wake_ns"] <= row["fault_end_ns"] <= row["old_reader_release_ns"]
        assert row["new_close_ns"] >= row["fault_end_ns"] and row["new_reader_release_ns"] >= row["new_close_ns"]
        for stem, end, begin in (("unmap_body", "unmap_end", "unmap_begin"), ("wake_delay", "wake", "delay_origin"), ("fault_wait", "fault_end", "fault_begin")):
            assert row[stem+"_ns"] == row[end+"_ns"]-row[begin+"_ns"] > 0
        assert row["old_fault_flags"] == 2580  # kernel-mode usercopy, no USER/TRIED/VMA_LOCK
        if prefault:
            assert row["new_last_fault_ns"] == row["ready_last_fault_ns"] <= row["delay_origin_ns"]
            assert row["new_last_fault_flags"] == 2644
        else:
            assert row["ready_last_fault_ns"] == 0 and row["new_last_fault_ns"] >= row["fault_end_ns"]
            assert row["new_last_fault_flags"] == 2580  # later callback, not first retry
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
