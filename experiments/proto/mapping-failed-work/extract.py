#!/usr/bin/env python3
"""Extract real KVM file-mapping owners and faults for pending effects of failed mremap callbacks."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view prefault dontunmap after_release cancel mmap_ns prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages move_failed move_errno move_ns restored_readers restored_vmas restored_opens restored_closes restored_faults restored_fault_view restored_stores restored_last_close_pgoff restored_last_close_pages restored_queued restored_pending restored_runs mincore_failed mincore_errno source_bad source_touch_ns touched_readers touched_vmas touched_opens touched_closes touched_faults touched_fault_view touched_stores touched_last_close_pgoff touched_last_close_pages before_readers before_vmas before_opens before_closes before_faults before_fault_view before_stores before_last_close_pgoff before_last_close_pages before_pending hold_ns held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages held_pending held_runs cancel_rc cancel_ns drain_ns drained_readers drained_vmas drained_opens drained_closes drained_faults drained_fault_view drained_stores drained_last_close_pgoff drained_last_close_pages work_queued work_pending work_runs work_canceled run_readers run_vmas run_closes run_view work_delay_ns snapshot_bad snapshot_ns mapped_bad mapped_touch_ns source_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed remap_calls remap_failures work_queued work_runs work_canceled work_after_release".split()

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
    assert totals==dict(zip(TOTALS,(32,32,0,0,32,0,64,64,96,16,96,96,32,32,32,16,16,8)))
    # Only the recorded mouse announcement split row 0. All bytes are in raw.
    broken="held_last_close_pages=[    1.982005] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\n3 held_pending=1"
    if broken in raw:
        assert raw.count(broken)==1
        raw=raw.replace(broken,"held_last_close_pages=3 held_pending=1")
    rows=[]
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row=fields(line.split("PX1_ROW ",1)[1],FIELDS)
        index=len(rows)
        layout=index//16+1
        prefault=(index//8)%2
        after=(index//2)%2
        cancel=index%2
        assert row["index"]==index and row["layout"]==layout and row["task_view"]==3-layout
        assert row["prefault"]==prefault and row["dontunmap"]==(index//4)%2 and row["after_release"]==after and row["cancel"]==cancel
        stages=(("initial",1,1,0,prefault*3,0),("restored",1,2,1,prefault*3,0),
                ("touched",1,2,1,3,0),("before",1-after,2,1+after,3,0),
                ("held",1-after,2,1+after,3,0),("drained",1-after,2,1+after,3,1-cancel),("final",0,2,2,3,1-cancel))
        for prefix,count,opened,closed,faults,stores in stages:
            assert row[prefix+"_readers"]==int(count!=0)
            for key,value in (("vmas",count),("opens",opened),("closes",closed),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(layout if faults else 0)
            assert row[prefix+"_last_close_pgoff"]==0
            assert row[prefix+"_last_close_pages"]==(3 if closed else 0)
        assert row["move_failed"]==1 and row["move_errno"]==5
        assert row["mincore_failed"]==1 and row["mincore_errno"]==12
        assert row["restored_queued"]==row["restored_pending"]==row["before_pending"]==row["held_pending"]==1
        assert row["restored_runs"]==row["held_runs"]==0
        assert row["work_queued"]==1 and row["work_pending"]==0 and row["work_runs"]==1-cancel and row["work_canceled"]==cancel
        assert row["run_readers"]==row["run_vmas"]==(0 if cancel else 1-after)
        assert row["run_closes"]==(0 if cancel else 1+after) and row["run_view"]==(0 if cancel else layout)
        assert row["cancel_rc"]==cancel
        if cancel:
            assert row["work_delay_ns"]==0 and row["cancel_ns"]>0
        else:
            assert row["work_delay_ns"]>0 and row["cancel_ns"]==0
        assert row["release_vmas"]==0 and row["release_closes"]==2
        assert row["first_page_faults"]==row["second_page_faults"]==row["third_page_faults"]==1
        assert all(row[k]==0 for k in ("prefault_bad","source_bad","snapshot_bad","mapped_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert (row["mapped_touch_ns"]==0) if after else row["mapped_touch_ns"]>0
        assert all(row[k]>0 for k in ("mmap_ns","move_ns","source_touch_ns","hold_ns","drain_ns","snapshot_ns","source_unmap_ns"))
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
