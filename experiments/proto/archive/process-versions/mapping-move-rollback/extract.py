#!/usr/bin/env python3
"""Extract real KVM file-mapping owners and faults after failed driver mremap callbacks."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view prefault occupied direction dontunmap mmap_ns victim_map_ns prefault_ns prefault_bad reader_close_ns initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages victim_before_readers victim_before_vmas victim_before_opens victim_before_closes victim_before_faults victim_before_fault_view victim_before_stores victim_before_last_close_pgoff victim_before_last_close_pages move_failed move_errno move_ns restored_readers restored_vmas restored_opens restored_closes restored_faults restored_fault_view restored_stores restored_last_close_pgoff restored_last_close_pages victim_after_readers victim_after_vmas victim_after_opens victim_after_closes victim_after_faults victim_after_fault_view victim_after_stores victim_after_last_close_pgoff victim_after_last_close_pages remap_calls remap_view remap_pgoff remap_pages mincore_failed mincore_errno source_bad source_touch_ns touched_readers touched_vmas touched_opens touched_closes touched_faults touched_fault_view touched_stores touched_last_close_pgoff touched_last_close_pages store_ns updated_bad update_ns hold_ns held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages victim_held_readers victim_held_vmas victim_held_opens victim_held_closes victim_held_faults victim_held_fault_view victim_held_stores victim_held_last_close_pgoff victim_held_last_close_pages victim_release_vmas victim_release_closes final_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
TOTALS = "created freed live wrong_layout reader_releases dirty_releases mappings_opened mappings_closed map_faults map_stores pages_allocated pages_freed remap_calls remap_failures".split()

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
    assert totals==dict(zip(TOTALS,(64,64,0,0,64,0,80,80,120,32,192,192,32,32)))
    rows=[]
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row=fields(line.split("PX1_ROW ",1)[1],FIELDS)
        index=len(rows)
        layout=index//16+1
        prefault=(index//8)%2
        occupied=(index//4)%2
        assert row["index"]==index and row["layout"]==layout and row["task_view"]==3-layout
        assert row["prefault"]==prefault and row["occupied"]==occupied and row["direction"]==(index//2)%2 and row["dontunmap"]==index%2
        stages=(("initial",1,1,0,prefault*3,0),("restored",1,2,1,prefault*3,0),
                ("touched",1,2,1,3,0),("held",1,2,1,3,1),("final",0,2,2,3,1))
        for prefix,count,opened,closed,faults,stores in stages:
            assert row[prefix+"_readers"]==int(count!=0)
            for key,value in (("vmas",count),("opens",opened),("closes",closed),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(layout if faults else 0)
            assert row[prefix+"_last_close_pgoff"]==0
            assert row[prefix+"_last_close_pages"]==(3 if closed else 0)
        for prefix in ("victim_before","victim_after","victim_held"):
            count=occupied if prefix=="victim_before" else 0
            faults=occupied*prefault*3
            assert row[prefix+"_readers"]==row[prefix+"_vmas"]==count
            assert row[prefix+"_opens"]==occupied and row[prefix+"_closes"]==occupied-count
            assert row[prefix+"_faults"]==faults and row[prefix+"_fault_view"]==(3-layout if faults else 0)
            assert row[prefix+"_stores"]==0 and row[prefix+"_last_close_pgoff"]==0
            assert row[prefix+"_last_close_pages"]==(3 if occupied and not count else 0)
        assert row["move_failed"]==1 and row["move_errno"]==5
        assert row["remap_calls"]==1 and row["remap_view"]==layout and row["remap_pgoff"]==0 and row["remap_pages"]==3
        assert row["mincore_failed"]==1 and row["mincore_errno"]==12
        assert row["release_vmas"]==0 and row["release_closes"]==2
        assert row["victim_release_vmas"]==0 and row["victim_release_closes"]==occupied
        assert row["first_page_faults"]==row["second_page_faults"]==row["third_page_faults"]==1
        assert all(row[k]==0 for k in ("prefault_bad","source_bad","updated_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert (row["victim_map_ns"]>0) if occupied else row["victim_map_ns"]==0
        assert all(row[k]>0 for k in ("mmap_ns","reader_close_ns","move_ns","source_touch_ns","store_ns","update_ns","hold_ns","final_unmap_ns"))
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
