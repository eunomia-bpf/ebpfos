#!/usr/bin/env python3
"""Extract both sleeping callbacks, short-copy bytes and original-file lifetime."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import struct

FIELDS = 'index remove_all offset nozero prefix length wait_ms old_view task_view old_id old_magic old_byte erms fsrm destination_mod8 mid_outside_bad second_outside_bad final_outside_bad copy_rc copy_errno copy_left reported_copied copy_ns mid_left second_left advice_begin_ns advice_end_ns advice_ns unmap0_ioctl_ns unmap1_ioctl_ns join_ns cleanup_ns initial_flags initial_fault_ns last_flags last_fault_ns first_faults second_faults third_faults done_release_vmas done_release_closes final_close_completed final_close_ns final_release_vmas final_release_closes mid_original_prefix second_original_prefix final_original_prefix final_zero_count final_sentinel_count original_past_progress original_zeroed changed_bytes initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages initial_completed initial_pins initial_copy_done initial_unmap_done initial_reader_release_ns held0_readers held0_vmas held0_opens held0_closes held0_faults held0_fault_view held0_stores held0_last_close_pgoff held0_last_close_pages held0_completed held0_pins held0_copy_done held0_unmap_done held0_reader_release_ns held1_readers held1_vmas held1_opens held1_closes held1_faults held1_fault_view held1_stores held1_last_close_pgoff held1_last_close_pages held1_completed held1_pins held1_copy_done held1_unmap_done held1_reader_release_ns done_readers done_vmas done_opens done_closes done_faults done_fault_view done_stores done_last_close_pgoff done_last_close_pages done_completed done_pins done_copy_done done_unmap_done done_reader_release_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages final_completed final_pins final_copy_done final_unmap_done final_reader_release_ns resident_failed resident_errno resident_resident discarded_failed discarded_errno discarded_resident hole1_failed hole1_errno hole1_resident third0_failed third0_errno third0_resident hole0_failed hole0_errno hole0_resident third1_failed third1_errno third1_resident final_hole0_failed final_hole0_errno final_hole0_resident final_third_failed final_third_errno final_third_resident mid_word_0 mid_word_1 mid_word_2 mid_word_3 mid_word_4 mid_word_5 mid_word_6 mid_word_7 mid_word_8 mid_word_9 mid_word_10 mid_word_11 mid_word_12 mid_word_13 mid_word_14 mid_word_15 mid_word_16 mid_word_17 mid_word_18 mid_word_19 mid_word_20 mid_word_21 mid_word_22 mid_word_23 second_word_0 second_word_1 second_word_2 second_word_3 second_word_4 second_word_5 second_word_6 second_word_7 second_word_8 second_word_9 second_word_10 second_word_11 second_word_12 second_word_13 second_word_14 second_word_15 second_word_16 second_word_17 second_word_18 second_word_19 second_word_20 second_word_21 second_word_22 second_word_23 final_word_0 final_word_1 final_word_2 final_word_3 final_word_4 final_word_5 final_word_6 final_word_7 final_word_8 final_word_9 final_word_10 final_word_11 final_word_12 final_word_13 final_word_14 final_word_15 final_word_16 final_word_17 final_word_18 final_word_19 final_word_20 final_word_21 final_word_22 final_word_23 stage0_gated stage0_page stage0_flags stage0_pin_active stage0_timer_readers stage0_timer_vmas stage0_timer_closes stage0_timer_completed stage0_timer_pins stage0_timer_file_refs stage0_timer_unmap_done stage0_resume_readers stage0_resume_vmas stage0_resume_closes stage0_resume_file_refs stage0_resume_view stage0_resume_magic stage0_resume_valid stage0_result stage0_begin_ns stage0_unlock_ns stage0_unmap_begin_ns stage0_unmap_end_ns stage0_delay_origin_ns stage0_wake_ns stage0_end_ns stage0_unmap_body_ns stage0_wake_delay_ns stage0_fault_wait_ns stage1_gated stage1_page stage1_flags stage1_pin_active stage1_timer_readers stage1_timer_vmas stage1_timer_closes stage1_timer_completed stage1_timer_pins stage1_timer_file_refs stage1_timer_unmap_done stage1_resume_readers stage1_resume_vmas stage1_resume_closes stage1_resume_file_refs stage1_resume_view stage1_resume_magic stage1_resume_valid stage1_result stage1_begin_ns stage1_unlock_ns stage1_unmap_begin_ns stage1_unmap_end_ns stage1_delay_origin_ns stage1_wake_ns stage1_end_ns stage1_unmap_body_ns stage1_wake_delay_ns stage1_fault_wait_ns'.split()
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
    assert "PX1_CLIENT cases=56 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (56,56,0,0,56,0,168,168,168,0,168,168,112,112,56,56,112,140,112,112,112)))
    # Join two exact kernel serial insertions in a parsing view. Raw is unchanged.
    repairs = (
        ("fi[    2.209642] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\nnal_word_3=0", "final_word_3=0"),
        ("stage0_begin_ns=262[    3.156081] clocksource: Watchdog remote CPU 3 read timed out\n8657229", "stage0_begin_ns=2628657229"),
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
        all_removed, d, nozero, prefix = index//28, (index%28)//4+1, (index//2)%2, (32 if index%2 else 8)
        length = prefix+64
        assert [row[k] for k in ("index","remove_all","offset","nozero","prefix","length","wait_ms","old_view","task_view")] == [index,all_removed,d,nozero,prefix,length,10,1,2]
        assert [row[k] for k in ("old_id","old_byte","old_magic")] == [index+1,0x21+index,0x51010000 | (index+1)]
        assert row["destination_mod8"] == d
        assert all(row[k] == 0 for k in ("erms","fsrm","mid_outside_bad","second_outside_bad","final_outside_bad","copy_rc","copy_errno"))
        assert row["copy_left"] == 64+d and row["reported_copied"] == prefix-d
        assert row["mid_left"] == row["second_left"] == 2**32-1
        stored = 8 if prefix == 8 else prefix-d
        mid = bytes([row["old_byte"]])*stored + bytes([238])*(96-stored)
        final = mid if nozero else bytes([row["old_byte"]])*(prefix-d)+bytes(64+d)+bytes([238])*(96-length)
        buffers = {stage: b"".join(struct.pack("<I",row[f"{stage}_word_{j}"]) for j in range(24)) for stage in ("mid","second","final")}
        assert buffers["mid"] == buffers["second"] == mid and buffers["final"] == final
        assert row["mid_original_prefix"] == row["second_original_prefix"] == stored
        assert row["final_original_prefix"] == final[:prefix].count(row["old_byte"])
        assert row["final_zero_count"] == final[:length].count(0)
        assert row["final_sentinel_count"] == final[:length].count(238)
        assert row["original_past_progress"] == final[prefix-d:length].count(row["old_byte"])
        assert row["original_zeroed"] == sum(a == row["old_byte"] and b == 0 for a,b in zip(mid[:length],final[:length]))
        assert row["changed_bytes"] == sum(a != b for a,b in zip(mid[:length],final[:length]))
        for stage,readers,vmas,closes,faults,completed,pins,copy_done,unmap_done,pgoff,pages in (
            ("initial",1,1,0,1,1,0,0,0,0,0),
            ("held0",1,2,1,2,1,1,0,1,1,1),
            ("held1",1,1-all_removed,2+all_removed,3,2,1,0,2,2 if all_removed else 0,1),
            ("done",1-all_removed,1-all_removed,2+all_removed,3,3,0,1,2,2 if all_removed else 0,1),
            ("final",0,0,3,3,3,0,1,2,2,1),
        ):
            expected = dict(readers=readers,vmas=vmas,opens=1 if stage=="initial" else 3,closes=closes,faults=faults,fault_view=1,stores=0,completed=completed,pins=pins,copy_done=copy_done,unmap_done=unmap_done,last_close_pgoff=pgoff,last_close_pages=pages)
            assert all(row[stage+"_"+k] == v for k,v in expected.items()), (index,stage)
            released = stage=="final" or (stage=="done" and all_removed)
            assert (row[stage+"_reader_release_ns"] > 0) == bool(released)
        assert [row[k] for k in ("first_faults","second_faults","third_faults","done_release_vmas","done_release_closes","final_close_completed","final_release_vmas","final_release_closes")] == [2,1,0,0,3 if all_removed else 0,2 if all_removed else 3,0,3]
        for stage in ("resident","discarded","hole1","third0","hole0","third1","final_hole0","final_third"):
            hole = stage in ("hole1","hole0","final_hole0") or (all_removed and stage in ("third1","final_third"))
            assert tuple(row[stage+"_"+k] for k in ("failed","errno","resident")) == ((1,12,255) if hole else (0,0,1 if stage=="resident" else 0))
        assert row["initial_flags"] == 2644 and row["last_flags"] == 2580
        for stage in range(2):
            s = "stage"+str(stage)+"_"
            vmas,closes,refs,completed,unmaps = (2,1,3,1,1) if stage==0 else (1-all_removed,2+all_removed,2-all_removed,2,2)
            expected = dict(gated=1,page=1-stage,flags=2580,pin_active=0,timer_readers=1,timer_vmas=vmas,timer_closes=closes,timer_completed=completed,timer_pins=1,timer_file_refs=refs,timer_unmap_done=unmaps,resume_readers=1,resume_vmas=vmas,resume_closes=closes,resume_file_refs=refs,resume_view=1,resume_magic=row["old_magic"],resume_valid=1,result=1024)
            assert all(row[s+k] == v for k,v in expected.items()), (index,s)
            assert row[s+"begin_ns"] <= row[s+"unlock_ns"] <= row[s+"unmap_begin_ns"] < row[s+"unmap_end_ns"] <= row[s+"delay_origin_ns"] < row[s+"wake_ns"] <= row[s+"end_ns"]
            for stem,end,begin in (("unmap_body","unmap_end","unmap_begin"),("wake_delay","wake","delay_origin"),("fault_wait","end","begin")):
                assert row[s+stem+"_ns"] == row[s+end+"_ns"]-row[s+begin+"_ns"] > 0
        assert row["initial_fault_ns"] < row["stage0_begin_ns"]
        assert row["stage0_unmap_end_ns"] <= row["advice_begin_ns"] < row["advice_end_ns"] <= row["stage0_delay_origin_ns"]
        assert row["stage0_end_ns"] < row["last_fault_ns"] <= row["stage1_begin_ns"]
        assert row["advice_ns"] == row["advice_end_ns"]-row["advice_begin_ns"] > 0
        if all_removed:
            assert row["stage1_unmap_begin_ns"] <= row["final_close_ns"] <= row["stage1_unmap_end_ns"]
            assert row["stage1_end_ns"] <= row["done_reader_release_ns"] == row["final_reader_release_ns"]
        else:
            assert row["stage1_end_ns"] < row["final_close_ns"] <= row["final_reader_release_ns"]
        assert all(row[k] > 0 for k in ("copy_ns","unmap0_ioctl_ns","unmap1_ioctl_ns","join_ns","cleanup_ns"))
        row.update({"run_"+k:v for k,v in totals.items()})
        rows.append(row)
    assert len(rows) == 56
    assert sum(r["original_zeroed"] for r in rows) == 56
    assert sum(r["original_past_progress"] for r in rows) == 56
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output,fieldnames=FIELDS+["run_"+k for k in TOTALS],lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
