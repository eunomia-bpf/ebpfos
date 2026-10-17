#!/usr/bin/env python3
"""Extract real KVM file-mapping owners and faults for pending versus executing work cancellation after failed mremap."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view prefault after_release wait_ms running mmap_ns prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages move_failed move_errno move_ns restored_readers restored_vmas restored_opens restored_closes restored_faults restored_fault_view restored_stores restored_last_close_pgoff restored_last_close_pages restored_pending restored_started mincore_failed mincore_errno source_bad source_touch_ns start_ns before_readers before_vmas before_opens before_closes before_faults before_fault_view before_stores before_last_close_pgoff before_last_close_pages before_pending before_started entered_ns hold_ns returned_held held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages held_cancel_calls held_cancel_done held_started held_pending held_runs cancel_rc cancel_ns release_join_ns drain_ns drained_readers drained_vmas drained_opens drained_closes drained_faults drained_fault_view drained_stores drained_last_close_pgoff drained_last_close_pages work_queued work_pending work_started work_runs work_canceled cancel_calls cancel_done cancel_result run_readers run_vmas run_closes run_view snapshot_bad snapshot_ns mapped_bad mapped_touch_ns source_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed remap_calls remap_failures work_queued work_runs work_canceled work_after_release work_started cancel_calls".split()

def fields(text,names):
    pairs = re.findall(r"([a-z_]+)=(-?\d+)",text)
    assert [key for key,_ in pairs] == names,text
    return {key:int(value) for key,value in pairs}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("csv",type=Path)
    args=parser.parse_args()
    raw=gzip.decompress((args.run/"console.log.gz").read_bytes()).decode().replace("\r\n","\n")
    assert "PX1_CLIENT cases=32 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL","WARNING:","Oops:","kernel BUG"))
    summaries=[line.split("PX1_RESULT ",1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries)==1
    totals=fields(summaries[0],TOTALS)
    assert totals==dict(zip(TOTALS,(32,32,0,0,32,0,64,64,96,16,96,96,32,32,32,16,16,8,16,32)))
    # Parse the unload summary above, then join only the two recorded splits.
    # Full raw remains unchanged, including its watchdog diagnostic.
    repairs=(
        ("initia[    3.132415] clocksource: Watchdog remote CPU 3 read timed out\nl_opens=1", "initial_opens=1"),
        ("run_v[    3.828256] PX1_RESULT created=32 freed=32 live=0 wrong_layout=0 reader_releases=32 dirty_releases=0 mappings_opened=64 mappings_closed=64 map_faults=96 map_stores=16 pages_allocated=96 pages_freed=96 remap_calls=32 remap_failures=32 work_queued=32 work_runs=16 work_canceled=16 work_after_release=8 work_started=16 cancel_calls=32\nmas=0", "run_vmas=0"),
    )
    for broken,joined in repairs:
        if broken in raw:
            assert raw.count(broken)==1
            raw=raw.replace(broken,joined)
    rows=[]
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row=fields(line.split("PX1_ROW ",1)[1],FIELDS)
        index=len(rows)
        layout=index//16+1
        prefault=(index//8)%2
        after=(index//4)%2
        running=index%2
        wait_ms=40 if (index//2)%2 else 10
        assert row["index"]==index and row["layout"]==layout and row["task_view"]==3-layout
        assert row["prefault"]==prefault and row["after_release"]==after and row["running"]==running and row["wait_ms"]==wait_ms
        stages=(("initial",1,1,0,prefault*3,0),("restored",1,2,1,prefault*3,0),
                ("before",1-after,2,1+after,3,0),("held",1-after,2,1+after,3,0),
                ("drained",1-after,2,1+after,3,running),("final",0,2,2,3,running))
        for prefix,count,opened,closed,faults,stores in stages:
            assert row[prefix+"_readers"]==int(count!=0)
            for key,value in (("vmas",count),("opens",opened),("closes",closed),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(layout if faults else 0)
            assert row[prefix+"_last_close_pgoff"]==0
            assert row[prefix+"_last_close_pages"]==(3 if closed else 0)
        assert row["move_failed"]==1 and row["move_errno"]==5 and row["mincore_failed"]==1 and row["mincore_errno"]==12
        assert row["restored_pending"]==1 and row["restored_started"]==0
        assert row["before_pending"]==1-running and row["before_started"]==running
        assert row["returned_held"]==1-running and row["held_cancel_calls"]==1 and row["held_cancel_done"]==1-running
        assert row["held_started"]==running and row["held_pending"]==row["held_runs"]==0
        assert row["cancel_rc"]==row["work_canceled"]==row["cancel_result"]==1-running
        assert row["work_queued"]==row["cancel_calls"]==row["cancel_done"]==1
        assert row["work_pending"]==0 and row["work_started"]==row["work_runs"]==running
        assert row["run_readers"]==row["run_vmas"]==(1-after if running else 0)
        assert row["run_closes"]==(1+after if running else 0) and row["run_view"]==(layout if running else 0)
        if running:
            assert row["start_ns"]>0 and row["release_join_ns"]>0 and row["cancel_ns"]>=row["hold_ns"]
        else:
            assert row["start_ns"]==row["release_join_ns"]==0
        assert row["release_vmas"]==0 and row["release_closes"]==2
        assert row["first_page_faults"]==row["second_page_faults"]==row["third_page_faults"]==1
        assert all(row[k]==0 for k in ("prefault_bad","source_bad","snapshot_bad","mapped_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert (row["mapped_touch_ns"]==0) if after else row["mapped_touch_ns"]>0
        assert all(row[k]>0 for k in ("mmap_ns","move_ns","source_touch_ns","entered_ns","hold_ns","cancel_ns","drain_ns","snapshot_ns","source_unmap_ns"))
        row.update({"run_"+k:v for k,v in totals.items()})
        rows.append(row)
    assert len(rows)==32
    with args.csv.open("w",newline="") as output:
        writer=csv.DictWriter(output,fieldnames=FIELDS+["run_"+k for k in TOTALS],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size<=1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")

if __name__=="__main__":
    main()
