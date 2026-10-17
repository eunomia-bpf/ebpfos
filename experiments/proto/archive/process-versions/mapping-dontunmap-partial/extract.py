#!/usr/bin/env python3
"""Extract real KVM file-mapping owners and faults after partial MREMAP_DONTUNMAP."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view prefault direction order first_owner second_owner last_owner mmap_ns prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages reader_close_ns move_ns relocated_readers relocated_vmas relocated_opens relocated_closes relocated_faults relocated_fault_view relocated_stores relocated_last_close_pgoff relocated_last_close_pages target_bad target_touch_ns target_readers target_vmas target_opens target_closes target_faults target_fault_view target_stores target_last_close_pgoff target_last_close_pages source_bad source_touch_ns both_readers both_vmas both_opens both_closes both_faults both_fault_view both_stores both_last_close_pgoff both_last_close_pages store_ns source_updated_bad target_updated_bad update_ns middle_unmap_ns split_readers split_vmas split_opens split_closes split_faults split_fault_view split_stores split_last_close_pgoff split_last_close_pages first_unmap_ns remaining_readers remaining_vmas remaining_opens remaining_closes remaining_faults remaining_fault_view remaining_stores remaining_last_close_pgoff remaining_last_close_pages remaining_bad remaining_touch_ns second_unmap_ns last_readers last_vmas last_opens last_closes last_faults last_fault_view last_stores last_last_close_pgoff last_last_close_pages hold_ns held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages retained_bad retained_touch_ns final_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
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
    assert "PX1_CLIENT cases=48 status=pass" in raw and "PX1_EXIT=0" in raw
    assert not any(w in raw for w in ("PX1_FAIL","WARNING:","Oops:","kernel BUG"))
    summaries=[line.split("PX1_RESULT ",1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries)==1
    totals=fields(summaries[0],TOTALS)
    assert totals==dict(zip(TOTALS,(48,48,0,0,48,0,192,192,192,48,144,144)))
    # Join only the two recorded serial-message splits in this run.
    # The unload summary was read above before joining its interrupted row.
    repairs=(
        ("spl[    3.105918] clocksource: Watchdog remote CPU 3 read timed out\nit_last_close_pgoff=1", "split_last_close_pgoff=1"),
        ("sourc[    5.518128] PX1_RESULT created=48 freed=48 live=0 wrong_layout=0 reader_releases=48 dirty_releases=0 mappings_opened=192 mappings_closed=192 map_faults=192 map_stores=48 pages_allocated=144 pages_freed=144\ne_updated_bad=0", "source_updated_bad=0"),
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
        layout=index//24+1
        prefault=(index//12)%2
        order=index%6
        first,second,last=((0,1,2),(0,2,1),(1,0,2),(1,2,0),(2,0,1),(2,1,0))[order]
        assert row["index"]==index and row["layout"]==layout and row["task_view"]==3-layout
        assert row["prefault"]==prefault and row["direction"]==(index//6)%2 and row["order"]==order
        assert (row["first_owner"],row["second_owner"],row["last_owner"])==(first,second,last)
        stages=(("initial",1,1,0,prefault*3,0,0),("relocated",2,2,0,prefault*3,0,0),
                ("target",2,2,0,3 if prefault else 1,0,0),("both",2,2,0,4,0,0),
                ("split",3,4,1,4,1,1),("remaining",2,4,2,4,1,first),
                ("last",1,4,3,4,1,second),("held",1,4,3,4,1,second),("final",0,4,4,4,1,last))
        for prefix,count,opened,closed,faults,stores,offset in stages:
            assert row[prefix+"_readers"]==int(count!=0)
            for key,value in (("vmas",count),("opens",opened),("closes",closed),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(layout if faults else 0)
            assert row[prefix+"_last_close_pgoff"]==offset
            assert row[prefix+"_last_close_pages"]==int(closed!=0)
        assert row["release_vmas"]==0 and row["release_closes"]==4
        assert row["first_page_faults"]==row["third_page_faults"]==1 and row["second_page_faults"]==2
        assert all(row[k]==0 for k in ("prefault_bad","target_bad","source_bad","source_updated_bad","target_updated_bad","remaining_bad","retained_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert all(row[k]>0 for k in ("mmap_ns","reader_close_ns","move_ns","target_touch_ns","source_touch_ns","store_ns","update_ns","middle_unmap_ns","first_unmap_ns","remaining_touch_ns","second_unmap_ns","hold_ns","retained_touch_ns","final_unmap_ns"))
        row.update({"run_"+k:v for k,v in totals.items()})
        rows.append(row)
    assert len(rows)==48
    with args.csv.open("w",newline="") as output:
        writer=csv.DictWriter(output,fieldnames=FIELDS+["run_"+k for k in TOTALS],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size<=1_000_000
    print(f"Extracted {len(rows)} rows, {len(rows[0])} columns, {args.csv.stat().st_size} bytes")

if __name__=="__main__":
    main()
