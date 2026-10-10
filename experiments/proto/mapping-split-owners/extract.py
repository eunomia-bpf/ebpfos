#!/usr/bin/env python3
"""Extract native file holders through VMA split and ordered partial unmaps."""
import argparse
import csv
import gzip
from pathlib import Path
import re

FIELDS = 'index layout task_view order prefault first_page second_page last_page mmap_ns prefault_ns prefault_bad initial_readers initial_vmas initial_opens initial_closes initial_faults initial_fault_view initial_stores initial_last_close_pgoff initial_last_close_pages reader_close_ns split_ns split_readers split_vmas split_opens split_closes split_faults split_fault_view split_stores split_last_close_pgoff split_last_close_pages restore_ns restored_readers restored_vmas restored_opens restored_closes restored_faults restored_fault_view restored_stores restored_last_close_pgoff restored_last_close_pages first_unmap_ns partial_readers partial_vmas partial_opens partial_closes partial_faults partial_fault_view partial_stores partial_last_close_pgoff partial_last_close_pages hold_ns held_readers held_vmas held_opens held_closes held_faults held_fault_view held_stores held_last_close_pgoff held_last_close_pages initial_bad touch_ns touched_readers touched_vmas touched_opens touched_closes touched_faults touched_fault_view touched_stores touched_last_close_pgoff touched_last_close_pages store_ns updated_bad update_ns second_unmap_ns single_readers single_vmas single_opens single_closes single_faults single_fault_view single_stores single_last_close_pgoff single_last_close_pages single_hold_ns single_held_readers single_held_vmas single_held_opens single_held_closes single_held_faults single_held_fault_view single_held_stores single_held_last_close_pgoff single_held_last_close_pages last_bad last_touch_ns last_unmap_ns final_readers final_vmas final_opens final_closes final_faults final_fault_view final_stores final_last_close_pgoff final_last_close_pages release_vmas release_closes first_page_faults second_page_faults third_page_faults'.split()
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
    # Two recorded device messages split row 1; join only their exact bytes
    # in this parsing view. The compressed raw console stays unchanged.
    repairs=(
        ("single_held_sto[    2.463906] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input2\nres=1", "single_held_stores=1"),
        ("third[    2.539976] input: AT Translated Set 2 keyboard as /devices/platform/i8042/serio0/input/input3\n_page_faults=1", "third_page_faults=1"),
    )
    for broken,joined in repairs:
        if broken in raw:
            assert raw.count(broken)==1
            raw=raw.replace(broken,joined)
    summaries=[line.split("PX1_RESULT ",1)[1] for line in raw.splitlines() if "PX1_RESULT " in line]
    assert len(summaries)==1
    totals=fields(summaries[0],TOTALS)
    assert totals==dict(zip(TOTALS,(48,48,0,0,48,0,144,144,120,48,144,144)))
    rows=[]
    orders=((0,1,2),(0,2,1),(1,0,2),(1,2,0),(2,0,1),(2,1,0))
    for line in raw.splitlines():
        if "PX1_ROW " not in line:
            continue
        row=fields(line.split("PX1_ROW ",1)[1],FIELDS)
        index=len(rows)
        assert row["index"]==index and row["layout"]==index//24+1 and row["task_view"]==3-row["layout"]
        order=(index//4)%6
        prefault=(index//2)%2
        first,second,last=orders[order]
        assert row["order"]==order and row["prefault"]==prefault
        assert (row["first_page"],row["second_page"],row["last_page"])==(first,second,last)
        expected_faults=3 if prefault else 2
        stages=(("initial",1,1,0,prefault*3,0),("split",3,3,0,prefault*3,0),
                ("restored",3,3,0,prefault*3,0),("partial",2,3,1,prefault*3,0),
                ("held",2,3,1,prefault*3,0),("touched",2,3,1,expected_faults,0),
                ("single",1,3,2,expected_faults,1),("single_held",1,3,2,expected_faults,1),
                ("final",0,3,3,expected_faults,1))
        for prefix,vmas,opens,closes,faults,stores in stages:
            assert row[prefix+"_readers"]==int(vmas!=0)
            for key,value in (("vmas",vmas),("opens",opens),("closes",closes),("faults",faults),("stores",stores)):
                assert row[prefix+"_"+key]==value
            assert row[prefix+"_fault_view"]==(row["layout"] if faults else 0)
            if closes:
                assert row[prefix+"_last_close_pgoff"]==(first,second,last)[closes-1]
                assert row[prefix+"_last_close_pages"]==1
        assert row["release_vmas"]==0 and row["release_closes"]==3
        for p,key in enumerate(("first_page_faults","second_page_faults","third_page_faults")):
            assert row[key]==int(prefault or p!=first)
        assert all(row[k]==0 for k in ("prefault_bad","initial_bad","updated_bad","last_bad"))
        assert (row["prefault_ns"]>0) if prefault else row["prefault_ns"]==0
        assert all(row[k]>0 for k in ("mmap_ns","reader_close_ns","split_ns","restore_ns","first_unmap_ns","hold_ns","touch_ns","store_ns","update_ns","second_unmap_ns","single_hold_ns","last_touch_ns","last_unmap_ns"))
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
