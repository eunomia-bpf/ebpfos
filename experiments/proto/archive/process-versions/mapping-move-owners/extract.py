#!/usr/bin/env python3
"""Extract native file holders through mapping relocation and stale source unmap."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view range prefault direction offset_pages length_pages mmap_ns prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages reader_close_ns move_ns relocated_readers relocated_vmas relocated_opens relocated_closes relocated_faults relocated_fault_view relocated_stores relocated_last_close_pgoff relocated_last_close_pages old_mincore_failed old_mincore_errno stale_unmap_rc stale_unmap_ns stale_readers stale_vmas stale_opens stale_closes stale_faults stale_fault_view stale_stores stale_last_close_pgoff stale_last_close_pages hold_ns held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages initial_bad touch_ns touched_readers touched_vmas touched_opens touched_closes touched_faults touched_fault_view touched_stores touched_last_close_pgoff touched_last_close_pages store_ns updated_bad update_ns source_unmap_ns only_moved_readers only_moved_vmas only_moved_opens only_moved_closes only_moved_faults only_moved_fault_view only_moved_stores only_moved_last_close_pgoff only_moved_last_close_pages moved_hold_ns moved_held_readers moved_held_vmas moved_held_opens moved_held_closes moved_held_faults moved_held_fault_view moved_held_stores moved_held_last_close_pgoff moved_held_last_close_pages moved_bad moved_touch_ns final_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed".split()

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
    # Join only the three recorded console-message splits. Every field and
    # value is present in raw; the compressed console stays unchanged.
    repairs=(
        ("held_last_close_pgo[    1.433901] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\nff=0", "held_last_close_pgoff=0"),
        ("only_moved_last_close[    2.420404] clocksource: Watchdog remote CPU 3 read timed out\n_pgoff=0", "only_moved_last_close_pgoff=0"),
        ("offset_page[    3.328973] px1-a (72) used greatest stack depth: 13688 bytes left\ns=2", "offset_pages=2"),
    )
    for broken,joined in repairs:
        if broken in raw:
            assert raw.count(broken)==1
            raw=raw.replace(broken,joined)
    summaries=[line.split("PX1_RESULT ",1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries)==1
    totals=fields(summaries[0],TOTALS)
    assert totals==dict(zip(TOTALS,(32,32,0,0,32,0,96,96,96,32,96,96)))
    rows=[]
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row=fields(line.split("PX1_ROW ",1)[1],FIELDS)
        index=len(rows)
        assert row["index"]==index and row["layout"]==index//16+1 and row["task_view"]==3-row["layout"]
        kind=(index//4)%4
        prefault=(index//2)%2
        offset=kind-1 if kind else 0
        length=1 if kind else 3
        vmas=1 if kind==0 else 3 if kind==2 else 2
        opens=vmas+1
        assert row["range"]==kind and row["prefault"]==prefault and row["direction"]==index%2
        assert row["offset_pages"]==offset and row["length_pages"]==length
        stages=(("initial",1,1,0,prefault*3,0),("relocated",vmas,opens,1,prefault*3,0),
                ("stale",vmas,opens,1,prefault*3,0),("held",vmas,opens,1,prefault*3,0),
                ("touched",vmas,opens,1,3,0),("only_moved",1,opens,opens-1,3,1),
                ("moved_held",1,opens,opens-1,3,1),("final",0,opens,opens,3,1))
        for prefix,count,opened,closed,faults,stores in stages:
            assert row[prefix+"_readers"]==int(count!=0)
            for key,value in (("vmas",count),("opens",opened),("closes",closed),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(row["layout"] if faults else 0)
        for prefix in ("relocated","stale","held","touched","final"):
            assert row[prefix+"_last_close_pgoff"]==offset and row[prefix+"_last_close_pages"]==length
        assert row["old_mincore_failed"]==1 and row["old_mincore_errno"]==12 and row["stale_unmap_rc"]==0
        assert row["release_vmas"]==0 and row["release_closes"]==opens
        assert row["first_page_faults"]==row["second_page_faults"]==row["third_page_faults"]==1
        assert all(row[k]==0 for k in ("prefault_bad","initial_bad","updated_bad","moved_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert all(row[k]>0 for k in ("mmap_ns","reader_close_ns","move_ns","stale_unmap_ns","hold_ns","touch_ns","store_ns","update_ns","source_unmap_ns","moved_hold_ns","moved_touch_ns","final_unmap_ns"))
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
