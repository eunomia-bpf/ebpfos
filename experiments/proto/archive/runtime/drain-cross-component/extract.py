#!/usr/bin/env python3
"""Extract native two-component gate histories and publication order."""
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
    rows=[]
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs=re.findall(r'(\w+)=(-?\d+)',line.split('PX1_ROW ',1)[1])
        assert len(pairs)==41,(len(pairs),line)
        r={k:int(v) for k,v in pairs}
        assert len(r)==len(pairs)
        rows.append(r)
    assert len(rows)==96 and [(r['index'],r['component']) for r in rows]==[(i,c) for i in range(48) for c in (0,1)]
    for index in range(48):
        pair=rows[index*2:index*2+2]
        for k in ('policy','close_first','call_first','hold_ms','repeat','blocked','rescued','middle_ns','observe_begin_ns','observe_end_ns','observe_ns','rescue_ns'):
            assert pair[0][k]==pair[1][k]
        policy,close,first,hold,repeat=(pair[0][k] for k in ('policy','close_first','call_first','hold_ms','repeat'))
        assert policy in range(3) and close in (0,1) and first in (0,1) and hold in (3,20) and repeat in (0,1)
        assert index==policy*16+close*8+first*4+(hold==20)*2+repeat
        blocked=int(policy==0)
        assert pair[close]['close_ns']<=pair[1-close]['close_ns']
        for i,r in enumerate(pair):
            assert r['destination']==1-i
            assert r['blocked']==r['rescued']==blocked
            assert r['middle_active']==int(blocked or i!=first)
            assert r['middle_published']==int(policy==1 and i==first)
            assert r['observed_active']==r['observed_cross_wait']==blocked
            assert r['observed_late_wait']==r['observed_closed']==1
            assert r['observed_published']==r['observed_root_done']==1-blocked
            assert r['wait_entries']==1+blocked
            assert (r['root_gen'],r['local_gen'],r['cross_gen'],r['late_gen'])==(1,1,1,2)
            assert r['old_after_publish']==int(policy==1 and i!=first)
            assert r['publish_active']==r['final_active']==r['errors']==0 and r['peak']==2 and r['published']==1
            assert 0<r['close_ns']<=r['cross_begin_ns']<=r['cross_end_ns']<=r['publish_ns']<=r['reopen_ns']
            assert pair[1-i]['close_ns']<=r['cross_begin_ns']
            assert r['middle_ns']<=r['observe_begin_ns']<=r['observe_end_ns']<=r['reopen_ns']
            assert r['cross_wait_ns']==r['cross_end_ns']-r['cross_begin_ns']
            assert r['observe_ns']==r['observe_end_ns']-r['observe_begin_ns']
            assert r['drain_ns']==r['publish_ns']-r['close_ns']
            if i==first:
                assert r['cross_begin_ns']<=r['middle_ns']
            else:
                assert r['middle_ns']<=r['cross_begin_ns']
            if blocked:
                assert r['observe_end_ns']<=r['rescue_ns']<=r['cross_end_ns']
            else:
                assert r['rescue_ns']==0 and r['publish_ns']<=r['observe_begin_ns']
                assert pair[first]['cross_end_ns']<=r['middle_ns']
            if policy==1 and i==first:
                assert r['publish_ns']<=r['middle_ns']<=pair[1-i]['cross_begin_ns']
            if policy!=1:
                assert pair[1-i]['cross_end_ns']<=r['publish_ns']
    summaries=[line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries)==1 and 'cases=48 status=pass' in summaries[0]
    totals=dict(cases=48,component_rows=len(rows),stalled_cases=sum(r['blocked'] for r in rows)//2,
                rescued_cases=sum(r['rescued'] for r in rows)//2,
                early_publications=sum(r['middle_published'] for r in rows),
                old_calls_after_publish=sum(r['old_after_publish'] for r in rows),
                late_blocked=sum(r['observed_late_wait'] for r in rows),
                old_cross_calls=sum(r['cross_gen']==1 for r in rows),
                new_late_calls=sum(r['late_gen']==2 for r in rows),empty_final=sum(r['final_active']==0 for r in rows))
    assert totals==dict(cases=48,component_rows=96,stalled_cases=16,rescued_cases=16,early_publications=16,
                        old_calls_after_publish=16,late_blocked=96,old_cross_calls=96,new_late_calls=96,empty_final=96)
    with a.out.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['run','record']+list(rows[0])+['total_'+k for k in totals],lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run),record='component',**r))
        writer.writerow(dict(run=str(a.run),record='module-result',total_cases=48))
        writer.writerow(dict(run=str(a.run),record='derived-totals',**{'total_'+k:v for k,v in totals.items()}))
    assert a.out.stat().st_size<=1_000_000
    print(f'96 component records from 48 KVM cases plus module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__=='__main__':
    main()
