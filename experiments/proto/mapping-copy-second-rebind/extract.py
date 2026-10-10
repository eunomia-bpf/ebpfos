#!/usr/bin/env python3
"""Extract old callback owners, replacement entries and the mixed copy prefix."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import struct

FIELDS = 'index warm remove_all offset nozero prefix length wait_ms old_view task_view old_id old_magic old_byte erms fsrm destination_mod8 mid_outside_bad second_outside_bad final_outside_bad copy_rc copy_errno copy_left reported_copied copy_ns mid_left second_left advice_begin_ns advice_end_ns advice_ns unmap0_ioctl_ns unmap1_ioctl_ns join_ns cleanup_ns initial_flags initial_fault_ns last_flags last_fault_ns first_faults second_faults third_faults done_release_vmas done_release_closes final_close_completed final_close_ns final_release_vmas final_release_closes mid_original_prefix second_original_prefix final_original_prefix final_zero_count final_sentinel_count original_past_progress original_zeroed changed_bytes initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages initial_completed initial_pins initial_copy_done initial_unmap_done initial_reader_release_ns held0_readers held0_vmas held0_opens held0_closes held0_faults held0_fault_view held0_stores held0_last_close_pgoff held0_last_close_pages held0_completed held0_pins held0_copy_done held0_unmap_done held0_reader_release_ns held1_readers held1_vmas held1_opens held1_closes held1_faults held1_fault_view held1_stores held1_last_close_pgoff held1_last_close_pages held1_completed held1_pins held1_copy_done held1_unmap_done held1_reader_release_ns done_readers done_vmas done_opens done_closes done_faults done_fault_view done_stores done_last_close_pgoff done_last_close_pages done_completed done_pins done_copy_done done_unmap_done done_reader_release_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages final_completed final_pins final_copy_done final_unmap_done final_reader_release_ns resident_failed resident_errno resident_resident discarded_failed discarded_errno discarded_resident hole1_failed hole1_errno hole1_resident third0_failed third0_errno third0_resident hole0_failed hole0_errno hole0_resident third1_failed third1_errno third1_resident final_hole0_failed final_hole0_errno final_hole0_resident final_third_failed final_third_errno final_third_resident mid_word_0 mid_word_1 mid_word_2 mid_word_3 mid_word_4 mid_word_5 mid_word_6 mid_word_7 mid_word_8 mid_word_9 mid_word_10 mid_word_11 mid_word_12 mid_word_13 mid_word_14 mid_word_15 mid_word_16 mid_word_17 mid_word_18 mid_word_19 mid_word_20 mid_word_21 mid_word_22 mid_word_23 second_word_0 second_word_1 second_word_2 second_word_3 second_word_4 second_word_5 second_word_6 second_word_7 second_word_8 second_word_9 second_word_10 second_word_11 second_word_12 second_word_13 second_word_14 second_word_15 second_word_16 second_word_17 second_word_18 second_word_19 second_word_20 second_word_21 second_word_22 second_word_23 final_word_0 final_word_1 final_word_2 final_word_3 final_word_4 final_word_5 final_word_6 final_word_7 final_word_8 final_word_9 final_word_10 final_word_11 final_word_12 final_word_13 final_word_14 final_word_15 final_word_16 final_word_17 final_word_18 final_word_19 final_word_20 final_word_21 final_word_22 final_word_23 new_view new_id new_magic new_byte rebind_begin_ns rebind_end_ns rebind_ns prefault_begin_ns prefault_end_ns prefault_ns verify_begin_ns verify_end_ns verify_ns verified_source_bad new_ready_flags new_ready_fault_ns new_done_flags new_done_fault_ns new_verified_flags new_verified_fault_ns new_native_faults new_verify_faults new_first_faults new_second_faults new_third_faults new_close_completed new_close_ns new_release_vmas new_release_closes final_new_prefix original_replaced sentinel_replaced rebound_readers rebound_vmas rebound_opens rebound_closes rebound_faults rebound_fault_view rebound_stores rebound_last_close_pgoff rebound_last_close_pages rebound_completed rebound_pins rebound_copy_done rebound_unmap_done rebound_reader_release_ns new_mapped_readers new_mapped_vmas new_mapped_opens new_mapped_closes new_mapped_faults new_mapped_fault_view new_mapped_stores new_mapped_last_close_pgoff new_mapped_last_close_pages new_mapped_completed new_mapped_pins new_mapped_copy_done new_mapped_unmap_done new_mapped_reader_release_ns new_ready_readers new_ready_vmas new_ready_opens new_ready_closes new_ready_faults new_ready_fault_view new_ready_stores new_ready_last_close_pgoff new_ready_last_close_pages new_ready_completed new_ready_pins new_ready_copy_done new_ready_unmap_done new_ready_reader_release_ns new_done_readers new_done_vmas new_done_opens new_done_closes new_done_faults new_done_fault_view new_done_stores new_done_last_close_pgoff new_done_last_close_pages new_done_completed new_done_pins new_done_copy_done new_done_unmap_done new_done_reader_release_ns new_verified_readers new_verified_vmas new_verified_opens new_verified_closes new_verified_faults new_verified_fault_view new_verified_stores new_verified_last_close_pgoff new_verified_last_close_pages new_verified_completed new_verified_pins new_verified_copy_done new_verified_unmap_done new_verified_reader_release_ns new_final_readers new_final_vmas new_final_opens new_final_closes new_final_faults new_final_fault_view new_final_stores new_final_last_close_pgoff new_final_last_close_pages new_final_completed new_final_pins new_final_copy_done new_final_unmap_done new_final_reader_release_ns new_cold_failed new_cold_errno new_cold_resident new_pre_failed new_pre_errno new_pre_resident final_hole1_failed final_hole1_errno final_hole1_resident rebound_word_0 rebound_word_1 rebound_word_2 rebound_word_3 rebound_word_4 rebound_word_5 rebound_word_6 rebound_word_7 rebound_word_8 rebound_word_9 rebound_word_10 rebound_word_11 rebound_word_12 rebound_word_13 rebound_word_14 rebound_word_15 rebound_word_16 rebound_word_17 rebound_word_18 rebound_word_19 rebound_word_20 rebound_word_21 rebound_word_22 rebound_word_23 stage0_gated stage0_page stage0_flags stage0_pin_active stage0_timer_readers stage0_timer_vmas stage0_timer_closes stage0_timer_completed stage0_timer_pins stage0_timer_file_refs stage0_timer_unmap_done stage0_resume_readers stage0_resume_vmas stage0_resume_closes stage0_resume_file_refs stage0_resume_view stage0_resume_magic stage0_resume_valid stage0_result stage0_begin_ns stage0_unlock_ns stage0_unmap_begin_ns stage0_unmap_end_ns stage0_delay_origin_ns stage0_wake_ns stage0_end_ns stage0_unmap_body_ns stage0_wake_delay_ns stage0_fault_wait_ns stage1_gated stage1_page stage1_flags stage1_pin_active stage1_timer_readers stage1_timer_vmas stage1_timer_closes stage1_timer_completed stage1_timer_pins stage1_timer_file_refs stage1_timer_unmap_done stage1_resume_readers stage1_resume_vmas stage1_resume_closes stage1_resume_file_refs stage1_resume_view stage1_resume_magic stage1_resume_valid stage1_result stage1_begin_ns stage1_unlock_ns stage1_unmap_begin_ns stage1_unmap_end_ns stage1_delay_origin_ns stage1_wake_ns stage1_end_ns stage1_unmap_body_ns stage1_wake_delay_ns stage1_fault_wait_ns'.split()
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
    assert totals == dict(zip(TOTALS, (112,112,0,0,112,0,224,224,224,0,336,336,112,112,56,56,112,168,112,112,112)))
    # Six exact observed serial insertions joined only in a parsing view.
    repairs = (
        ("h[    1.490424] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\neld0_last_close_pages=1", "held0_last_close_pages=1"),
        ("new_verified_re[    2.420346] clocksource: Watchdog remote CPU 3 read timed out\nader_release_ns=0", "new_verified_reader_release_ns=0"),
        ("new_done_unmap_done=0[    7.420215] clocksource: Marking clocksource tsc unstable due to inter CPU skew\n new_done_reader", "new_done_unmap_done=0 new_done_reader"),
        ("new_done_reader[    7.421097] clocksource: CPU1      17705542065 < CPU0      17705542879 (cycles)\n_release_ns=0", "new_done_reader_release_ns=0"),
        ("ne[    7.421097] tsc: Marking TSC unstable due to clocksource watchdog\nw_verified_readers=1", "new_verified_readers=1"),
        ("stage0_beg[   15.209474] px1-b (72) used greatest stack depth: 13248 bytes left\nin_ns=14592383437", "stage0_begin_ns=14592383437"),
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
        warm,d,nozero,prefix = index//28,(index%28)//4+1,(index//2)%2,(32 if index%2 else 8)
        length = prefix+64
        assert [row[k] for k in ("index","warm","remove_all","offset","nozero","prefix","length","wait_ms","old_view","task_view","new_view")] == [index,warm,1,d,nozero,prefix,length,10,1,2,2]
        assert [row[k] for k in ("old_id","old_byte","old_magic","new_id","new_byte","new_magic")] == [2*index+1,0x21+2*index,0x51010000 | (2*index+1),2*index+2,0x22+2*index,0x51020000 | (2*index+2)]
        assert row["destination_mod8"] == d
        assert all(row[k] == 0 for k in ("erms","fsrm","mid_outside_bad","second_outside_bad","final_outside_bad","copy_rc","copy_errno","original_past_progress","original_zeroed","verified_source_bad","new_verify_faults"))
        assert row["copy_left"] == 64 and row["reported_copied"] == prefix
        assert row["mid_left"] == row["second_left"] == 2**32-1
        stored = 8 if prefix == 8 else prefix-d
        mid = bytes([row["old_byte"]])*stored + bytes([238])*(96-stored)
        final = bytes([row["old_byte"]])*(prefix-d)+bytes([row["new_byte"]])*d+(bytes([238])*64 if nozero else bytes(64))+bytes([238])*(96-length)
        buffers = {stage: b"".join(struct.pack("<I",row[f"{stage}_word_{j}"]) for j in range(24)) for stage in ("mid","second","rebound","final")}
        assert buffers["mid"] == buffers["second"] == buffers["rebound"] == mid and buffers["final"] == final
        assert row["mid_original_prefix"] == row["second_original_prefix"] == stored
        assert row["final_original_prefix"] == prefix-d and row["final_new_prefix"] == d
        assert row["final_zero_count"] == final[:length].count(0)
        assert row["final_sentinel_count"] == final[:length].count(238)
        assert row["original_replaced"] == (d if prefix==8 else 0)
        assert row["sentinel_replaced"] == (d if prefix==32 else 0)
        assert row["changed_bytes"] == sum(a != b for a,b in zip(mid[:length],final[:length]))
        for stage,readers,vmas,closes,faults,completed,pins,copy_done,unmap_done,pgoff,pages in (
            ("initial",1,1,0,1,1,0,0,0,0,0),
            ("held0",1,2,1,2,1,1,0,1,1,1),
            ("held1",1,0,3,3,2,1,0,2,2,1),
            ("rebound",1,0,3,3,2,1,0,2,2,1),
            ("done",0,0,3,3,3,0,1,2,2,1),
            ("final",0,0,3,3,3,0,1,2,2,1),
        ):
            expected = dict(readers=readers,vmas=vmas,opens=1 if stage=="initial" else 3,closes=closes,faults=faults,fault_view=1,stores=0,completed=completed,pins=pins,copy_done=copy_done,unmap_done=unmap_done,last_close_pgoff=pgoff,last_close_pages=pages)
            assert all(row[stage+"_"+k] == v for k,v in expected.items()), (index,stage)
            assert (row[stage+"_reader_release_ns"] > 0) == (stage in ("done","final"))
        for stage,readers,vmas,closes,faults in (("new_mapped",1,1,0,0),("new_ready",1,1,0,warm),("new_done",1,1,0,1),("new_verified",1,1,0,1),("new_final",0,0,1,1)):
            expected = dict(readers=readers,vmas=vmas,opens=1,closes=closes,faults=faults,fault_view=2 if faults else 0,stores=0,completed=faults,pins=0,copy_done=0,unmap_done=0,last_close_pgoff=0,last_close_pages=1 if closes else 0)
            assert all(row[stage+"_"+k] == v for k,v in expected.items()), (index,stage)
            assert (row[stage+"_reader_release_ns"] > 0) == (stage=="new_final")
        assert [row[k] for k in ("first_faults","second_faults","third_faults","done_release_vmas","done_release_closes","final_close_completed","final_release_vmas","final_release_closes")] == [2,1,0,0,3,2,0,3]
        assert [row[k] for k in ("new_native_faults","new_first_faults","new_second_faults","new_third_faults","new_close_completed","new_release_vmas","new_release_closes")] == [1-warm,1,0,0,1,0,1]
        for stage in ("resident","discarded","hole1","third0","hole0","third1","final_hole0","final_third","new_cold","new_pre","final_hole1"):
            hole = stage in ("hole1","hole0","third1","final_third","final_hole1")
            resident = 1 if stage in ("resident","final_hole0") else warm if stage=="new_pre" else 0
            assert tuple(row[stage+"_"+k] for k in ("failed","errno","resident")) == ((1,12,255) if hole else (0,0,resident))
        assert row["initial_flags"] == 2644 and row["last_flags"] == 2580
        assert row["new_ready_flags"] == (2644 if warm else 0)
        assert row["new_done_flags"] == row["new_verified_flags"] == (2644 if warm else 2612)
        assert row["new_verified_fault_ns"] == row["new_done_fault_ns"]
        for stage in range(2):
            s = "stage"+str(stage)+"_"
            vmas,closes,refs,completed,unmaps = (2,1,3,1,1) if stage==0 else (0,3,1,2,2)
            expected = dict(gated=1,page=1-stage,flags=2580,pin_active=0,timer_readers=1,timer_vmas=vmas,timer_closes=closes,timer_completed=completed,timer_pins=1,timer_file_refs=refs,timer_unmap_done=unmaps,resume_readers=1,resume_vmas=vmas,resume_closes=closes,resume_file_refs=refs,resume_view=1,resume_magic=row["old_magic"],resume_valid=1,result=1024)
            assert all(row[s+k] == v for k,v in expected.items()), (index,s)
            assert row[s+"begin_ns"] <= row[s+"unlock_ns"] <= row[s+"unmap_begin_ns"] < row[s+"unmap_end_ns"] <= row[s+"delay_origin_ns"] < row[s+"wake_ns"] <= row[s+"end_ns"]
            for stem,end,begin in (("unmap_body","unmap_end","unmap_begin"),("wake_delay","wake","delay_origin"),("fault_wait","end","begin")):
                assert row[s+stem+"_ns"] == row[s+end+"_ns"]-row[s+begin+"_ns"] > 0
        assert row["initial_fault_ns"] < row["stage0_begin_ns"]
        assert row["stage0_unmap_end_ns"] <= row["advice_begin_ns"] < row["advice_end_ns"] <= row["stage0_delay_origin_ns"]
        assert row["stage0_end_ns"] < row["last_fault_ns"] <= row["stage1_begin_ns"]
        assert row["stage1_unmap_begin_ns"] <= row["final_close_ns"] <= row["stage1_unmap_end_ns"] <= row["rebind_begin_ns"] < row["rebind_end_ns"] <= row["prefault_begin_ns"] <= row["prefault_end_ns"] <= row["stage1_delay_origin_ns"]
        if warm:
            assert row["prefault_begin_ns"] <= row["new_ready_fault_ns"] == row["new_done_fault_ns"] <= row["prefault_end_ns"]
        else:
            assert row["new_ready_fault_ns"] == 0
            assert row["stage1_end_ns"] < row["new_done_fault_ns"] <= row["done_reader_release_ns"]
        assert row["stage1_end_ns"] <= row["done_reader_release_ns"] == row["final_reader_release_ns"] <= row["verify_begin_ns"] < row["verify_end_ns"] <= row["new_close_ns"] <= row["new_final_reader_release_ns"]
        for stem in ("advice","rebind","prefault","verify"):
            assert row[stem+"_ns"] == row[stem+"_end_ns"]-row[stem+"_begin_ns"] >= 0
        assert all(row[k] > 0 for k in ("copy_ns","unmap0_ioctl_ns","unmap1_ioctl_ns","join_ns","cleanup_ns","advice_ns","rebind_ns","verify_ns"))
        row.update({"run_"+k:v for k,v in totals.items()})
        rows.append(row)
    assert len(rows) == 56
    assert sum(r["new_native_faults"] for r in rows) == 28
    assert sum(r["final_new_prefix"] for r in rows) == 224
    assert sum(r["original_replaced"] for r in rows) == sum(r["sentinel_replaced"] for r in rows) == 112
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output,fieldnames=FIELDS+["run_"+k for k in TOTALS],lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
