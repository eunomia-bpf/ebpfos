#!/usr/bin/env python3
"""Extract native counter histories, merge results and single-counter replay."""
import argparse
import csv
import gzip
from pathlib import Path
import re


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL','WARNING:','Oops:','kernel BUG'))
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=(-?\d+)', line.split('PX1_ROW ',1)[1])
        assert len(pairs)==44, (len(pairs),line)
        r = {k:int(v) for k,v in pairs}
        assert len(r)==len(pairs)
        rows.append(r)
    assert len(rows)==96 and [r['index'] for r in rows]==list(range(96))
    assert len({tuple(r[k] for k in ('method','phase','old_delta','new_delta','repeat')) for r in rows})==96
    for r in rows:
        m,phase,d,c,repeat = (r[k] for k in ('method','phase','old_delta','new_delta','repeat'))
        assert m in range(4) and phase in range(3) and d in (7,19) and c in (3,11) and repeat in (0,1)
        assert r['index']==m*24+phase*8+(d==19)*4+(c==11)*2+repeat
        snap_old=100+(d if phase==0 else 0)
        seen=100+(d if phase!=2 else 0)
        merge=(seen,100+c,snap_old+c,seen+c)[m]
        final=merge+(d if phase==2 else 0)
        old_return=(100 if phase!=2 or m==0 else 100+c)+d
        assert (r['old_gen'],r['new_gen'],r['owner_gen'])==(1,2,1)
        assert (r['old_return'],r['new_return'])==(old_return,100+c)
        assert (r['snap_old'],r['snap_new'],r['merge_seen'],r['merge_result'],r['final'])==(snap_old,100+c,seen,merge,final)
        assert (r['oracle_new_return'],r['oracle_old_return'],r['oracle_final'])==(100+c,100+c+d,100+c+d)
        assert r['final_match']==int(final==100+c+d)
        assert r['old_return_match']==int(old_return==100+c+d) and r['new_return_match']==1
        assert r['missing']==100+c+d-final
        assert (r['old_refs'],r['new_refs'],r['new_refs_after_drop'],r['new_freed_after_drop'],r['old_refs_final'])==(2,2,1,0,1)
        assert (r['old_free_value'],r['new_free_value'])==(final,100+c)
        assert (r['old_freed'],r['new_freed'],r['errors'])==(1,1,0)
        assert 0<r['publish_ns']<=r['new_update_ns']<=r['old_update_ns']<=r['rollback_ns']
        assert r['new_update_ns']<=r['snapshot_ns']<=r['merge_begin_ns']<=r['merge_end_ns']<=r['rollback_ns']
        if phase==0:
            assert r['old_update_ns']<=r['snapshot_ns']
        elif phase==1:
            assert r['snapshot_ns']<=r['old_update_ns']<=r['merge_begin_ns']
        else:
            assert r['merge_end_ns']<=r['old_update_ns']
        assert r['rollback_ns']<=r['grace_begin_ns']<=r['grace_end_ns']
        assert r['merge_ns']==r['merge_end_ns']-r['merge_begin_ns']
        assert r['grace_ns']==r['grace_end_ns']-r['grace_begin_ns']
    summaries=[line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries)==1 and 'cases=96 status=pass' in summaries[0]
    totals=dict(cases=len(rows),final_match=sum(r['final_match'] for r in rows),
                old_return_match=sum(r['old_return_match'] for r in rows),
                new_return_match=sum(r['new_return_match'] for r in rows),
                both_match=sum(r['final_match'] and r['old_return_match'] for r in rows),
                missing_candidate=sum(r['method']==0 and r['missing']==r['new_delta'] for r in rows),
                missing_old=sum(r['method']!=0 and r['missing']==r['old_delta'] for r in rows),
                final_match_old_return_differs=sum(r['final_match'] and not r['old_return_match'] for r in rows),
                missing_sum=sum(r['missing'] for r in rows),old_freed=sum(r['old_freed'] for r in rows),
                new_freed=sum(r['new_freed'] for r in rows))
    assert totals==dict(cases=96,final_match=48,old_return_match=24,new_return_match=96,both_match=24,
                        missing_candidate=24,missing_old=24,final_match_old_return_differs=24,
                        missing_sum=480,old_freed=96,new_freed=96),totals
    with a.out.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['run','record']+list(rows[0])+['total_'+k for k in totals],lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run),record='case',**r))
        writer.writerow(dict(run=str(a.run),record='module-result',total_cases=96))
        writer.writerow(dict(run=str(a.run),record='derived-totals',**{'total_'+k:v for k,v in totals.items()}))
    assert a.out.stat().st_size<=1_000_000
    print(f'96 KVM cases plus module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__=='__main__':
    main()
