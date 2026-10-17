#!/usr/bin/env python3
"""Extract native copy recovery faults separately from verification reads."""
import argparse
import csv
import gzip
from pathlib import Path
import re
import struct

FIELDS = "index partial discard old_view task_view nozero prefix length wait_ms offset destination_mod8 erms fsrm mid_outside_bad final_outside_bad old_id old_magic old_byte advice_begin_ns advice_end_ns advice_ns verify_begin_ns verify_end_ns verify_ns native_extra_first_faults verify_extra_first_faults initial_last_fault_flags initial_last_fault_ns post_last_fault_flags post_last_fault_ns done_last_fault_flags done_last_fault_ns verified_last_fault_flags verified_last_fault_ns verified_first_faults verified_fault_completed verified_source_bad post_copy_done post_left post_outside_bad first_map_mid_pages first_map_mid_pgoff first_map_mid_perms third_map_mid_pages third_map_mid_pgoff third_map_mid_perms first_map_post_pages first_map_post_pgoff first_map_post_perms third_map_post_pages third_map_post_pgoff third_map_post_perms first_map_done_pages first_map_done_pgoff first_map_done_perms third_map_done_pages third_map_done_pgoff third_map_done_perms first_map_verified_pages first_map_verified_pgoff first_map_verified_perms third_map_verified_pages third_map_verified_pgoff third_map_verified_perms first_post_failed first_post_errno first_post_resident third_post_failed third_post_errno third_post_resident first_verified_failed first_verified_errno first_verified_resident third_verified_failed third_verified_errno third_verified_resident advised_held_readers advised_held_vmas advised_held_opens advised_held_closes advised_held_faults advised_held_fault_view advised_held_stores advised_held_last_close_pgoff advised_held_last_close_pages verified_readers verified_vmas verified_opens verified_closes verified_faults verified_fault_view verified_stores verified_last_close_pgoff verified_last_close_pages post_word_0 post_word_1 post_word_2 post_word_3 post_word_4 post_word_5 post_word_6 post_word_7 post_word_8 post_word_9 post_word_10 post_word_11 post_word_12 post_word_13 post_word_14 post_word_15 post_word_16 post_word_17 post_word_18 post_word_19 post_word_20 post_word_21 post_word_22 post_word_23 initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages unmapped_readers unmapped_vmas unmapped_opens unmapped_closes unmapped_faults unmapped_fault_view unmapped_stores unmapped_last_close_pgoff unmapped_last_close_pages old_held_readers old_held_vmas old_held_opens old_held_closes old_held_faults old_held_fault_view old_held_stores old_held_last_close_pgoff old_held_last_close_pages first_mid_failed first_mid_errno first_mid_resident third_mid_failed third_mid_errno third_mid_resident first_done_failed first_done_errno first_done_resident third_done_failed third_done_errno third_done_resident hole_failed hole_errno final_hole_failed final_hole_errno unmap_ioctl_ns release_ioctl_ns join_ns copy_ioctl_failed copy_ioctl_errno copy_left reported_copied copy_ns mid_length mid_left mid_original_prefix mid_zero_count mid_sentinel_count final_original_prefix final_zero_count final_sentinel_count original_past_progress original_zeroed changed_bytes final_tail_sentinels mid_word_0 mid_word_1 mid_word_2 mid_word_3 mid_word_4 mid_word_5 mid_word_6 mid_word_7 mid_word_8 mid_word_9 mid_word_10 mid_word_11 mid_word_12 mid_word_13 mid_word_14 mid_word_15 mid_word_16 mid_word_17 mid_word_18 mid_word_19 mid_word_20 mid_word_21 mid_word_22 mid_word_23 final_word_0 final_word_1 final_word_2 final_word_3 final_word_4 final_word_5 final_word_6 final_word_7 final_word_8 final_word_9 final_word_10 final_word_11 final_word_12 final_word_13 final_word_14 final_word_15 final_word_16 final_word_17 final_word_18 final_word_19 final_word_20 final_word_21 final_word_22 final_word_23 old_done_readers old_done_vmas old_done_opens old_done_closes old_done_faults old_done_fault_view old_done_stores old_done_last_close_pgoff old_done_last_close_pages old_final_readers old_final_vmas old_final_opens old_final_closes old_final_faults old_final_fault_view old_final_stores old_final_last_close_pgoff old_final_last_close_pages cleanup_ns final_close_ns final_reader_release_ns final_close_completed final_release_vmas final_release_closes old_gated old_gate_page old_fault_flags old_fault_completed old_close_completed old_pins old_fault_result timer_readers timer_vmas timer_closes timer_completed timer_pins timer_file_refs timer_unmap_done resume_view resume_magic resume_valid resume_readers resume_vmas resume_closes resume_file_refs fault_begin_ns unlock_ns unmap_begin_ns close_ns unmap_end_ns delay_origin_ns wake_ns fault_end_ns old_reader_release_ns unmap_body_ns wake_delay_ns fault_wait_ns old_release_vmas old_release_closes old_copy_done old_unmap_done old_first_faults old_second_faults old_third_faults".split()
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
    assert "PX1_CLIENT cases=64 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL", "WARNING:", "Oops:", "kernel BUG"))
    summaries = [line.split("PX1_RESULT ", 1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries) == 1
    totals = fields(summaries[0], TOTALS)
    assert totals == dict(zip(TOTALS, (64,64,0,0,64,0,192,192,160,0,192,192,64,64,64,64,64,64,64,64,64)))
    # Exact row-5 numeric split in a parsing view only; raw remains unchanged.
    broken = "mid_word_13=4008636[    3.101399] clocksource: Watchdog remote CPU 3 read timed out\n142"
    if broken in raw:
        assert raw.count(broken) == 1
        raw = raw.replace(broken, "mid_word_13=4008636142")
    rows = []
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row = fields(line.split("PX1_ROW ", 1)[1], FIELDS)
        index = len(rows)
        discard,offset,nozero,prefix = index//32,(index%32)//4,(index//2)%2,(32 if index%2 else 8)
        native_extra,verify_extra = int(discard and offset != 0),int(discard and offset == 0)
        length = prefix+64
        assert [row[k] for k in ("index","partial","discard","old_view","task_view","nozero","prefix","length","wait_ms","offset","destination_mod8")] == [index,1,discard,1,2,nozero,prefix,length,10,offset,offset]
        assert row["erms"] == row["fsrm"] == row["mid_outside_bad"] == row["final_outside_bad"] == row["post_outside_bad"] == row["verified_source_bad"] == 0
        assert [row[k] for k in ("old_id","old_byte","old_magic")] == [index+1,0x21+index,0x51010000 | (index+1)]
        assert row["copy_left"] == 64 and row["reported_copied"] == prefix
        assert row["mid_length"] == length and row["mid_left"] == row["post_left"] == 2**32-1 and row["post_copy_done"] == 0
        assert [row[k] for k in ("native_extra_first_faults","verify_extra_first_faults","verified_first_faults","verified_fault_completed")] == [native_extra,verify_extra,1+discard,2+discard]
        buffers = {stage: b"".join(struct.pack("<I", row[f"{stage}_word_{j}"]) for j in range(24)) for stage in ("mid","post","final")}
        stored = 8 if prefix == 8 else prefix-offset
        mid = bytes([row["old_byte"]])*stored + bytes([238])*(96-stored)
        final = bytes([row["old_byte"]])*prefix + (bytes([238])*64 if nozero else bytes(64)) + bytes([238])*(96-length)
        assert buffers["mid"] == buffers["post"] == mid and buffers["final"] == final
        expected_counts = {
            "mid_original_prefix": mid[:prefix].count(row["old_byte"]),
            "mid_zero_count": mid[:length].count(0),
            "mid_sentinel_count": mid[:length].count(238),
            "final_original_prefix": final[:prefix].count(row["old_byte"]),
            "final_zero_count": final[:length].count(0),
            "final_sentinel_count": final[:length].count(238),
            "original_past_progress": final[prefix:length].count(row["old_byte"]),
            "original_zeroed": sum(a == row["old_byte"] and b == 0 for a,b in zip(mid[:length],final[:length])),
            "changed_bytes": sum(a != b for a,b in zip(mid[:length],final[:length])),
            "final_tail_sentinels": final[length:].count(238),
        }
        assert all(row[k] == v for k,v in expected_counts.items())
        assert row["original_past_progress"] == row["original_zeroed"] == 0
        for stage,readers,vmas,opens,closes,faults,pgoff,pages in (
            ("initial",1,1,1,0,1,0,0),
            ("unmapped",1,2,3,1,2,1,1),
            ("old_held",1,2,3,1,2,1,1),
            ("advised_held",1,2,3,1,2,1,1),
            ("old_done",1,2,3,1,2+native_extra,1,1),
            ("verified",1,2,3,1,2+discard,1,1),
            ("old_final",0,0,3,3,2+discard,2,1),
        ):
            for key,value in (("readers",readers),("vmas",vmas),("opens",opens),("closes",closes),("faults",faults),("fault_view",1),("stores",0),("last_close_pgoff",pgoff),("last_close_pages",pages)):
                assert row[stage+"_"+key] == value
        for stage in ("mid","post","done","verified"):
            first_resident = 0 if (discard and stage == "post") or (verify_extra and stage == "done") else 1
            for page in ("first","third"):
                assert tuple(row[f"{page}_{stage}_{k}"] for k in ("failed","errno","resident")) == (0,0,first_resident if page == "first" else 0)
                assert tuple(row[f"{page}_map_{stage}_{k}"] for k in ("pages","pgoff","perms")) == (1,0 if page == "first" else 2,9)
        assert row["hole_failed"] == row["final_hole_failed"] == 1 and row["hole_errno"] == row["final_hole_errno"] == 12
        assert row["copy_ioctl_failed"] == row["copy_ioctl_errno"] == 0
        assert all(row[k] > 0 for k in ("unmap_ioctl_ns","release_ioctl_ns","join_ns","copy_ns","cleanup_ns","advice_ns","verify_ns"))
        assert [row[k] for k in ("old_gated","old_gate_page","old_fault_completed","old_close_completed","old_pins","old_fault_result")] == [1,1,2+native_extra,1,0,1024]
        assert [row[k] for k in ("timer_readers","timer_vmas","timer_closes","timer_completed","timer_pins","timer_file_refs","timer_unmap_done")] == [1,2,1,1,1,3,1]
        assert [row[k] for k in ("resume_view","resume_magic","resume_valid","resume_readers","resume_vmas","resume_closes","resume_file_refs")] == [1,row["old_magic"],1,1,2,1,3]
        assert [row[k] for k in ("old_release_vmas","old_release_closes","old_copy_done","old_unmap_done","old_first_faults","old_second_faults","old_third_faults")] == [0,0,1,1,1+native_extra,1,0]
        assert [row[k] for k in ("final_close_completed","final_release_vmas","final_release_closes")] == [2+discard,0,3]
        assert row["fault_begin_ns"] <= row["unlock_ns"] <= row["unmap_begin_ns"] <= row["close_ns"] <= row["unmap_end_ns"] <= row["advice_begin_ns"] < row["advice_end_ns"] <= row["delay_origin_ns"] < row["wake_ns"] <= row["fault_end_ns"] <= row["verify_begin_ns"] < row["verify_end_ns"] <= row["final_close_ns"] <= row["final_reader_release_ns"]
        assert row["old_reader_release_ns"] == 0
        assert row["initial_last_fault_flags"] == 2644
        assert row["post_last_fault_flags"] == row["done_last_fault_flags"] == row["old_fault_flags"] == 2580
        assert row["initial_last_fault_ns"] <= row["post_last_fault_ns"] <= row["fault_begin_ns"]
        if native_extra:
            assert row["fault_end_ns"] < row["done_last_fault_ns"] <= row["verify_begin_ns"]
        else:
            assert row["done_last_fault_ns"] == row["post_last_fault_ns"]
        if verify_extra:
            assert row["verified_last_fault_flags"] == 2644
            assert row["verify_begin_ns"] <= row["verified_last_fault_ns"] <= row["verify_end_ns"]
        else:
            assert row["verified_last_fault_flags"] == 2580
            assert row["verified_last_fault_ns"] == row["done_last_fault_ns"]
        for stem,end,begin in (("unmap_body","unmap_end","unmap_begin"),("wake_delay","wake","delay_origin"),("fault_wait","fault_end","fault_begin"),("advice","advice_end","advice_begin"),("verify","verify_end","verify_begin")):
            assert row[stem+"_ns"] == row[end+"_ns"]-row[begin+"_ns"] > 0
        row.update({"run_"+k:v for k,v in totals.items()})
        rows.append(row)
    assert len(rows) == 64
    assert sum(r["native_extra_first_faults"] for r in rows) == 28
    assert sum(r["verify_extra_first_faults"] for r in rows) == 4
    with args.csv.open("w", newline="") as output:
        writer = csv.DictWriter(output,fieldnames=FIELDS+["run_"+k for k in TOTALS],lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    assert args.csv.stat().st_size <= 1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")


if __name__ == "__main__":
    main()
