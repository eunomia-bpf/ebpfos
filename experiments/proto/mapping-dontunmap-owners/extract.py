#!/usr/bin/env python3
"""Extract real KVM file-mapping owners and faults after MREMAP_DONTUNMAP."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view prefault direction first_source repeat mmap_ns prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages reader_close_ns move_ns relocated_readers relocated_vmas relocated_opens relocated_closes relocated_faults relocated_fault_view relocated_stores relocated_last_close_pgoff relocated_last_close_pages target_bad target_touch_ns target_readers target_vmas target_opens target_closes target_faults target_fault_view target_stores target_last_close_pgoff target_last_close_pages source_bad source_touch_ns both_readers both_vmas both_opens both_closes both_faults both_fault_view both_stores both_last_close_pgoff both_last_close_pages store_ns source_updated_bad target_updated_bad update_ns first_unmap_ns remaining_readers remaining_vmas remaining_opens remaining_closes remaining_faults remaining_fault_view remaining_stores remaining_last_close_pgoff remaining_last_close_pages hold_ns held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages retained_bad retained_touch_ns final_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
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
    summaries=[line.split("PX1_RESULT ",1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries)==1
    totals=fields(summaries[0],TOTALS)
    assert totals==dict(zip(TOTALS,(32,32,0,0,32,0,64,64,192,32,96,96)))
    rows=[]
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row=fields(line.split("PX1_ROW ",1)[1],FIELDS)
        index=len(rows)
        layout=index//16+1
        prefault=(index//8)%2
        assert row["index"]==index and row["layout"]==layout and row["task_view"]==3-layout
        assert row["prefault"]==prefault and row["direction"]==(index//4)%2
        assert row["first_source"]==(index//2)%2 and row["repeat"]==index%2
        stages=(("initial",1,1,0,prefault*3,0),("relocated",2,2,0,prefault*3,0),
                ("target",2,2,0,3,0),("both",2,2,0,6,0),
                ("remaining",1,2,1,6,1),("held",1,2,1,6,1),("final",0,2,2,6,1))
        for prefix,count,opened,closed,faults,stores in stages:
            assert row[prefix+"_readers"]==int(count!=0)
            for key,value in (("vmas",count),("opens",opened),("closes",closed),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(layout if faults else 0)
            assert row[prefix+"_last_close_pgoff"]==0
            assert row[prefix+"_last_close_pages"]==(3 if closed else 0)
        assert row["release_vmas"]==0 and row["release_closes"]==2
        assert row["first_page_faults"]==row["second_page_faults"]==row["third_page_faults"]==2
        assert all(row[k]==0 for k in ("prefault_bad","target_bad","source_bad","source_updated_bad","target_updated_bad","retained_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert all(row[k]>0 for k in ("mmap_ns","reader_close_ns","move_ns","target_touch_ns","source_touch_ns","store_ns","update_ns","first_unmap_ns","hold_ns","retained_touch_ns","final_unmap_ns"))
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
