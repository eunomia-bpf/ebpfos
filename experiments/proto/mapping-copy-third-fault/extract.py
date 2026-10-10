#!/usr/bin/env python3
"""Extract three sleeping faults, current-address retries and deferred release."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import struct

FIELDS = 'index rebind offset nozero prefix length wait_ms task_view a_view b_view c_view a_id b_id c_id a_byte b_byte c_byte a_magic b_magic c_magic erms fsrm destination_mod8 copy_rc copy_errno copy_left reported_copied copy_ns mid_left third_left outside_bad advice_begin_ns advice_end_ns advice_ns map_b_begin_ns map_b_end_ns map_b_ns map_c_begin_ns map_c_end_ns map_c_ns verify_begin_ns verify_end_ns source_bad unmap0_ioctl_ns unmap1_ioctl_ns unmap2_ioctl_ns join_ns cleanup_ns initial_flags initial_fault_ns b_flags b_fault_ns c_flags c_fault_ns a_first_faults a_second_faults a_page_two_faults b_first_faults b_second_faults b_third_faults c_first_faults c_second_faults c_third_faults final_a_prefix final_b_prefix final_c_prefix zero_count sentinel_count a_past_progress a_zeroed a_replaced sentinel_replaced initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages initial_completed initial_pins initial_copy_done initial_unmap_done initial_reader_release_ns held0_readers held0_vmas held0_opens held0_closes held0_faults held0_fault_view held0_stores held0_last_close_pgoff held0_last_close_pages held0_completed held0_pins held0_copy_done held0_unmap_done held0_reader_release_ns held1_readers held1_vmas held1_opens held1_closes held1_faults held1_fault_view held1_stores held1_last_close_pgoff held1_last_close_pages held1_completed held1_pins held1_copy_done held1_unmap_done held1_reader_release_ns a_third_readers a_third_vmas a_third_opens a_third_closes a_third_faults a_third_fault_view a_third_stores a_third_last_close_pgoff a_third_last_close_pages a_third_completed a_third_pins a_third_copy_done a_third_unmap_done a_third_reader_release_ns a_done_readers a_done_vmas a_done_opens a_done_closes a_done_faults a_done_fault_view a_done_stores a_done_last_close_pgoff a_done_last_close_pages a_done_completed a_done_pins a_done_copy_done a_done_unmap_done a_done_reader_release_ns a_final_readers a_final_vmas a_final_opens a_final_closes a_final_faults a_final_fault_view a_final_stores a_final_last_close_pgoff a_final_last_close_pages a_final_completed a_final_pins a_final_copy_done a_final_unmap_done a_final_reader_release_ns b_mapped_readers b_mapped_vmas b_mapped_opens b_mapped_closes b_mapped_faults b_mapped_fault_view b_mapped_stores b_mapped_last_close_pgoff b_mapped_last_close_pages b_mapped_completed b_mapped_pins b_mapped_copy_done b_mapped_unmap_done b_mapped_reader_release_ns b_held_readers b_held_vmas b_held_opens b_held_closes b_held_faults b_held_fault_view b_held_stores b_held_last_close_pgoff b_held_last_close_pages b_held_completed b_held_pins b_held_copy_done b_held_unmap_done b_held_reader_release_ns b_done_readers b_done_vmas b_done_opens b_done_closes b_done_faults b_done_fault_view b_done_stores b_done_last_close_pgoff b_done_last_close_pages b_done_completed b_done_pins b_done_copy_done b_done_unmap_done b_done_reader_release_ns b_final_readers b_final_vmas b_final_opens b_final_closes b_final_faults b_final_fault_view b_final_stores b_final_last_close_pgoff b_final_last_close_pages b_final_completed b_final_pins b_final_copy_done b_final_unmap_done b_final_reader_release_ns c_mapped_readers c_mapped_vmas c_mapped_opens c_mapped_closes c_mapped_faults c_mapped_fault_view c_mapped_stores c_mapped_last_close_pgoff c_mapped_last_close_pages c_mapped_completed c_mapped_pins c_mapped_copy_done c_mapped_unmap_done c_mapped_reader_release_ns c_done_readers c_done_vmas c_done_opens c_done_closes c_done_faults c_done_fault_view c_done_stores c_done_last_close_pgoff c_done_last_close_pages c_done_completed c_done_pins c_done_copy_done c_done_unmap_done c_done_reader_release_ns c_verified_readers c_verified_vmas c_verified_opens c_verified_closes c_verified_faults c_verified_fault_view c_verified_stores c_verified_last_close_pgoff c_verified_last_close_pages c_verified_completed c_verified_pins c_verified_copy_done c_verified_unmap_done c_verified_reader_release_ns c_final_readers c_final_vmas c_final_opens c_final_closes c_final_faults c_final_fault_view c_final_stores c_final_last_close_pgoff c_final_last_close_pages c_final_completed c_final_pins c_final_copy_done c_final_unmap_done c_final_reader_release_ns a_close_completed a_close_ns a_release_vmas a_release_closes b_close_completed b_close_ns b_release_vmas b_release_closes c_close_completed c_close_ns c_release_vmas c_release_closes discarded_failed discarded_errno discarded_resident b_resident_failed b_resident_errno b_resident_resident third_hole_failed third_hole_errno third_hole_resident final_pre_failed final_pre_errno final_pre_resident final_resident_failed final_resident_errno final_resident_resident hole1_failed hole1_errno hole1_resident hole2_failed hole2_errno hole2_resident first_word_0 first_word_1 first_word_2 first_word_3 first_word_4 first_word_5 first_word_6 first_word_7 first_word_8 first_word_9 first_word_10 first_word_11 first_word_12 first_word_13 first_word_14 first_word_15 first_word_16 first_word_17 first_word_18 first_word_19 first_word_20 first_word_21 first_word_22 first_word_23 second_word_0 second_word_1 second_word_2 second_word_3 second_word_4 second_word_5 second_word_6 second_word_7 second_word_8 second_word_9 second_word_10 second_word_11 second_word_12 second_word_13 second_word_14 second_word_15 second_word_16 second_word_17 second_word_18 second_word_19 second_word_20 second_word_21 second_word_22 second_word_23 third_word_0 third_word_1 third_word_2 third_word_3 third_word_4 third_word_5 third_word_6 third_word_7 third_word_8 third_word_9 third_word_10 third_word_11 third_word_12 third_word_13 third_word_14 third_word_15 third_word_16 third_word_17 third_word_18 third_word_19 third_word_20 third_word_21 third_word_22 third_word_23 rebound_word_0 rebound_word_1 rebound_word_2 rebound_word_3 rebound_word_4 rebound_word_5 rebound_word_6 rebound_word_7 rebound_word_8 rebound_word_9 rebound_word_10 rebound_word_11 rebound_word_12 rebound_word_13 rebound_word_14 rebound_word_15 rebound_word_16 rebound_word_17 rebound_word_18 rebound_word_19 rebound_word_20 rebound_word_21 rebound_word_22 rebound_word_23 final_word_0 final_word_1 final_word_2 final_word_3 final_word_4 final_word_5 final_word_6 final_word_7 final_word_8 final_word_9 final_word_10 final_word_11 final_word_12 final_word_13 final_word_14 final_word_15 final_word_16 final_word_17 final_word_18 final_word_19 final_word_20 final_word_21 final_word_22 final_word_23 stage0_gated stage0_page stage0_flags stage0_pin_active stage0_timer_readers stage0_timer_vmas stage0_timer_closes stage0_timer_completed stage0_timer_pins stage0_timer_file_refs stage0_timer_unmap_done stage0_resume_readers stage0_resume_vmas stage0_resume_closes stage0_resume_file_refs stage0_resume_view stage0_resume_magic stage0_resume_valid stage0_result stage0_begin_ns stage0_unlock_ns stage0_unmap_begin_ns stage0_unmap_end_ns stage0_delay_origin_ns stage0_wake_ns stage0_end_ns stage0_unmap_body_ns stage0_wake_delay_ns stage0_fault_wait_ns stage1_gated stage1_page stage1_flags stage1_pin_active stage1_timer_readers stage1_timer_vmas stage1_timer_closes stage1_timer_completed stage1_timer_pins stage1_timer_file_refs stage1_timer_unmap_done stage1_resume_readers stage1_resume_vmas stage1_resume_closes stage1_resume_file_refs stage1_resume_view stage1_resume_magic stage1_resume_valid stage1_result stage1_begin_ns stage1_unlock_ns stage1_unmap_begin_ns stage1_unmap_end_ns stage1_delay_origin_ns stage1_wake_ns stage1_end_ns stage1_unmap_body_ns stage1_wake_delay_ns stage1_fault_wait_ns stage2_gated stage2_page stage2_flags stage2_pin_active stage2_timer_readers stage2_timer_vmas stage2_timer_closes stage2_timer_completed stage2_timer_pins stage2_timer_file_refs stage2_timer_unmap_done stage2_resume_readers stage2_resume_vmas stage2_resume_closes stage2_resume_file_refs stage2_resume_view stage2_resume_magic stage2_resume_valid stage2_result stage2_begin_ns stage2_unlock_ns stage2_unmap_begin_ns stage2_unmap_end_ns stage2_delay_origin_ns stage2_wake_ns stage2_end_ns stage2_unmap_body_ns stage2_wake_delay_ns stage2_fault_wait_ns'.split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed gated_faults timer_wakes copy_calls short_copies unmap_calls closes_during_fault pin_gets pin_puts retry_returns".split()


def fields(text, names):
    pairs = re.findall(r"([a-z_][a-z_0-9]*)=(-?\d+)", text)
    # Measured client used a_third_faults twice: page-two count first,
    # then third-sleep total. Keep both values by their known schema position.
    if names is FIELDS:
        assert len(pairs) == len(names), text
        i = names.index("a_page_two_faults")
        if pairs[i][0] == "a_third_faults":
            pairs[i] = ("a_page_two_faults", pairs[i][1])
    assert len(set(names)) == len(names)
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
    assert totals == dict(zip(TOTALS, (140,140,0,0,140,0,252,252,252,0,420,420,168,168,56,56,168,224,168,168,168)))
    # Eight exact serial insertions in a parsing view only. Extract totals
    # before joining the module-summary insertion; original raw is unchanged.
    repairs = (
        ("c_verified_com[    1.291535] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\npleted=0", "c_verified_completed=0"),
        ("b_fi[    2.437419] clocksource: Watchdog remote CPU 3 read timed out\nnal_vmas=0", "b_final_vmas=0"),
        ("stag[    9.245553] px1-b (105) used greatest stack depth: 13584 bytes left\ne0_unmap_body_ns=6560", "stage0_unmap_body_ns=6560"),
        (" first[    9.437366] clocksource: Marking clocksource tsc unstable due to inter CPU skew\n_word_1=14990278", " first_word_1=14990278"),
        ("first_word_1=14990278[    9.438291] clocksource: CPU1      22476386846 < CPU0      22476388034 (cycles)\n01", "first_word_1=1499027801"),
        ("first_word_2=[    9.438291] tsc: Marking TSC unstable due to clocksource watchdog\n4008636142", "first_word_2=4008636142"),
        ("reboun[   17.575342] px1-b (73) used greatest stack depth: 13248 bytes left\nd_word_17=400863", "rebound_word_17=400863"),
        ("rebound_word_17=400863[   17.576736] PX1_RESULT created=140 freed=140 live=0 wrong_layout=0 reader_releases=140 dirty_releases=0 mappings_opened=252 mappings_closed=252 map_faults=252 map_stores=0 pages_allocated=420 pages_freed=420 gated_faults=168 timer_wakes=168 copy_calls=56 short_copies=56 unmap_calls=168 closes_during_fault=224 pin_gets=168 pin_puts=168 retry_returns=168\n6142", "rebound_word_17=4008636142"),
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
        index = len(rows); rebind,d,nozero,prefix = index//28,(index%28)//4+1,(index//2)%2,(32 if index%2 else 8)
        length=prefix+64; aid=2*index+1 if not rebind else 57+3*(index-28); bid=aid+1; cid=bid+1 if rebind else 0
        assert [row[k] for k in ("index","rebind","offset","nozero","prefix","length","wait_ms","task_view","a_view","b_view","c_view")] == [index,rebind,d,nozero,prefix,length,10,2,1,2,rebind]
        assert [row[k] for k in ("a_id","b_id","c_id","a_byte","b_byte","c_byte","a_magic","b_magic","c_magic")] == [aid,bid,cid,32+aid,32+bid,32+cid if rebind else 0,0x51010000|aid,0x51020000|bid,(0x51010000|cid) if rebind else 0]
        assert row["destination_mod8"] == d
        assert all(row[k]==0 for k in ("erms","fsrm","copy_rc","copy_errno","outside_bad","source_bad","final_b_prefix"))
        left=64 if rebind else 64+d; progress=length-left; stored=8 if prefix==8 else prefix-d
        assert row["copy_left"]==left and row["reported_copied"]==progress
        assert row["mid_left"]==row["third_left"]==2**32-1
        mid=bytes([row["a_byte"]])*stored+bytes([238])*(96-stored)
        if rebind:
            final=bytes([row["a_byte"]])*(prefix-d)+bytes([row["c_byte"]])*d+(bytes([238])*64 if nozero else bytes(64))+bytes([238])*(96-length)
        else:
            final=mid if nozero else bytes([row["a_byte"]])*(prefix-d)+bytes(64+d)+bytes([238])*(96-length)
        buffers={s:b"".join(struct.pack("<I",row[f"{s}_word_{j}"]) for j in range(24)) for s in ("first","second","third","rebound","final")}
        assert all(buffers[s]==mid for s in ("first","second","third","rebound")) and buffers["final"]==final
        expected_counts=dict(final_a_prefix=final[:prefix].count(row["a_byte"]),final_c_prefix=d if rebind else 0,zero_count=final[:length].count(0),sentinel_count=final[:length].count(238),a_past_progress=final[progress:length].count(row["a_byte"]),a_zeroed=sum(a==row["a_byte"] and b==0 for a,b in zip(mid[:prefix],final[:prefix])),a_replaced=d if rebind and prefix==8 else 0,sentinel_replaced=d if rebind and prefix==32 else 0)
        assert all(row[k]==v for k,v in expected_counts.items())
        for stage,readers,vmas,opens,closes,faults,completed,pins,copy_done,unmap_done,pgoff,pages in (
            ("initial",1,1,1,0,1,1,0,0,0,0,0),("held0",1,2,3,1,2,1,1,0,1,1,1),
            ("held1",1,0,3,3,3,2,1,0,2,2,1),("a_third",1,0,3,3,3,3,0,0,2,2,1),
            ("a_done",0,0,3,3,3,3,0,1,2,2,1),("a_final",0,0,3,3,3,3,0,1,2,2,1),
            ("b_mapped",1,1,1,0,0,0,0,0,0,0,0),("b_held",1,0,1,1,1,0,1,0,1,0,1),
            ("b_done",0,0,1,1,1,1,0,0,1,0,1),("b_final",0,0,1,1,1,1,0,0,1,0,1),
        ):
            fault_view=2 if stage.startswith("b_") and faults else 1 if faults else 0
            expected=dict(readers=readers,vmas=vmas,opens=opens,closes=closes,faults=faults,fault_view=fault_view,stores=0,completed=completed,pins=pins,copy_done=copy_done,unmap_done=unmap_done,last_close_pgoff=pgoff,last_close_pages=pages)
            assert all(row[stage+"_"+k]==v for k,v in expected.items()),(index,stage)
            assert (row[stage+"_reader_release_ns"]>0)==(stage in ("a_done","a_final","b_done","b_final"))
        for stage in ("c_mapped","c_done","c_verified","c_final"):
            faults=int(rebind and stage!="c_mapped"); closed=int(rebind and stage=="c_final")
            expected=dict(readers=rebind-closed,vmas=rebind-closed,opens=rebind,closes=closed,faults=faults,fault_view=faults,stores=0,completed=faults,pins=0,copy_done=0,unmap_done=0,last_close_pgoff=0,last_close_pages=closed)
            assert all(row[stage+"_"+k]==v for k,v in expected.items()),(index,stage)
            assert (row[stage+"_reader_release_ns"]>0)==bool(closed)
        assert [row[k] for k in ("a_first_faults","a_second_faults","a_page_two_faults","b_first_faults","b_second_faults","b_third_faults","c_first_faults","c_second_faults","c_third_faults")] == [2,1,0,1,0,0,rebind,0,0]
        assert [row[k] for k in ("a_close_completed","a_release_vmas","a_release_closes","b_close_completed","b_release_vmas","b_release_closes","c_close_completed","c_release_vmas","c_release_closes")] == [2,0,3,0,0,1,rebind,0,rebind]
        for stage in ("discarded","b_resident","third_hole","final_pre","final_resident","hole1","hole2"):
            hole=stage in ("third_hole","hole1","hole2") or (not rebind and stage in ("final_pre","final_resident"))
            resident=int(rebind and stage=="final_resident")
            assert tuple(row[stage+"_"+k] for k in ("failed","errno","resident"))==((1,12,255) if hole else (0,0,resident))
        assert row["initial_flags"]==2644 and row["b_flags"]==2612 and row["c_flags"]==(2612 if rebind else 0)
        for stage in range(3):
            s="stage"+str(stage)+"_"
            vmas,closes,refs,completed,unmaps,view,magic,page,flags = (2,1,3,1,1,1,row["a_magic"],1,2580) if stage==0 else (0,3,1,2,2,1,row["a_magic"],0,2580) if stage==1 else (0,1,1,0,1,2,row["b_magic"],0,2612)
            expected=dict(gated=1,page=page,flags=flags,pin_active=0,timer_readers=1,timer_vmas=vmas,timer_closes=closes,timer_completed=completed,timer_pins=1,timer_file_refs=refs,timer_unmap_done=unmaps,resume_readers=1,resume_vmas=vmas,resume_closes=closes,resume_file_refs=refs,resume_view=view,resume_magic=magic,resume_valid=1,result=1024)
            assert all(row[s+k]==v for k,v in expected.items()),(index,s)
            assert row[s+"begin_ns"]<=row[s+"unlock_ns"]<=row[s+"unmap_begin_ns"]<row[s+"unmap_end_ns"]<=row[s+"delay_origin_ns"]<row[s+"wake_ns"]<=row[s+"end_ns"]
            for stem,end,begin in (("unmap_body","unmap_end","unmap_begin"),("wake_delay","wake","delay_origin"),("fault_wait","end","begin")):
                assert row[s+stem+"_ns"]==row[s+end+"_ns"]-row[s+begin+"_ns"]>0
        assert row["initial_fault_ns"]<row["stage0_begin_ns"]
        assert row["stage0_unmap_end_ns"]<=row["advice_begin_ns"]<row["advice_end_ns"]<=row["stage0_delay_origin_ns"]
        assert row["stage0_end_ns"]<row["stage1_begin_ns"]
        assert row["stage1_unmap_end_ns"]<=row["map_b_begin_ns"]<row["map_b_end_ns"]<=row["stage1_delay_origin_ns"]
        assert row["stage1_end_ns"]<row["b_fault_ns"]<=row["stage2_begin_ns"]
        assert row["stage2_end_ns"]<=row["b_done_reader_release_ns"]<=row["a_done_reader_release_ns"]==row["a_final_reader_release_ns"]
        assert row["b_done_reader_release_ns"]==row["b_final_reader_release_ns"]
        assert row["stage1_unmap_begin_ns"]<=row["a_close_ns"]<=row["stage1_unmap_end_ns"] and row["stage2_unmap_begin_ns"]<=row["b_close_ns"]<=row["stage2_unmap_end_ns"]
        if rebind:
            assert row["stage2_unmap_end_ns"]<=row["map_c_begin_ns"]<row["map_c_end_ns"]<=row["stage2_delay_origin_ns"]
            assert row["stage2_end_ns"]<row["c_fault_ns"]<=row["b_done_reader_release_ns"]<=row["verify_begin_ns"]<row["verify_end_ns"]<=row["c_close_ns"]<=row["c_final_reader_release_ns"]
        else:
            assert all(row[k]==0 for k in ("map_c_begin_ns","map_c_end_ns","c_fault_ns","verify_begin_ns","verify_end_ns","c_close_ns"))
        for stem in ("advice","map_b","map_c"):
            assert row[stem+"_ns"]==row[stem+"_end_ns"]-row[stem+"_begin_ns"]>=0
        assert all(row[k]>0 for k in ("copy_ns","unmap0_ioctl_ns","unmap1_ioctl_ns","unmap2_ioctl_ns","join_ns","cleanup_ns"))
        row.update({"run_"+k:v for k,v in totals.items()}); rows.append(row)
    assert len(rows)==56
    assert sum(r["final_c_prefix"] for r in rows)==112
    assert sum(r["a_replaced"] for r in rows)==sum(r["sentinel_replaced"] for r in rows)==56
    assert sum(r["a_zeroed"] for r in rows)==sum(r["a_past_progress"] for r in rows)==28
    with args.csv.open("w",newline="") as output:
        writer=csv.DictWriter(output,fieldnames=FIELDS+["run_"+k for k in TOTALS],lineterminator="\n")
        writer.writeheader();writer.writerows(rows)
    assert args.csv.stat().st_size<=1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__=="__main__":
    main()
