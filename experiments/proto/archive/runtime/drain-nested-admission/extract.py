#!/usr/bin/env python3
"""Extract native admission/drain snapshots without claiming unbounded hangs."""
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
        assert len(pairs)==36, (len(pairs),line)
        r = {k:int(v) for k,v in pairs}
        assert len(r)==len(pairs)
        rows.append(r)
    assert len(rows)==48 and [r['index'] for r in rows]==list(range(48))
    assert len({tuple(r[k] for k in ('policy','path','hold_ms','repeat')) for r in rows})==48
    for r in rows:
        policy,path,hold,repeat = (r[k] for k in ('policy','path','hold_ms','repeat'))
        assert policy in range(3) and path in (0,1) and hold in (3,20) and repeat in range(4)
        assert r['index']==policy*16+path*8+(hold==20)*4+repeat
        blocked=int(policy==0 or (policy==1 and path==1))
        assert r['blocked']==r['observed_active']==r['observed_nested_wait']==r['rescued']==blocked
        assert r['observed_late_wait']==r['observed_closed']==1
        assert r['observed_root_done']==r['observed_published']==1-blocked
        assert r['wait_entries']==1+blocked
        assert (r['root_gen'],r['nested_gen'],r['late_gen'])==(1,1,2)
        assert r['publish_active']==r['final_active']==r['errors']==0 and r['peak']==2
        assert r['nested_returned']==r['root_returned']==r['late_returned']==r['published']==1
        assert 0<r['close_ns']<=r['nested_begin_ns']<=r['nested_end_ns']<=r['publish_ns']<=r['reopen_ns']
        assert r['nested_begin_ns']<=r['observe_begin_ns']<=r['observe_end_ns']<=r['reopen_ns']
        assert r['nested_wait_ns']==r['nested_end_ns']-r['nested_begin_ns']
        assert r['observe_ns']==r['observe_end_ns']-r['observe_begin_ns']
        assert r['drain_ns']==r['publish_ns']-r['close_ns']
        if blocked:
            assert r['observe_end_ns']<=r['rescue_ns']<=r['nested_end_ns']
        else:
            assert r['rescue_ns']==0 and r['publish_ns']<=r['observe_begin_ns']
    summaries=[line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries)==1 and 'cases=48 status=pass' in summaries[0]
    totals=dict(cases=len(rows),blocked=sum(r['blocked'] for r in rows),
                direct_blocked=sum(r['blocked'] and r['path']==0 for r in rows),
                delegated_blocked=sum(r['blocked'] and r['path']==1 for r in rows),
                rescued=sum(r['rescued'] for r in rows),
                published_before_observation=sum(r['observed_published'] for r in rows),
                late_blocked=sum(r['observed_late_wait'] for r in rows),
                old_nested=sum(r['nested_gen']==1 for r in rows),
                new_late=sum(r['late_gen']==2 for r in rows),
                empty_final=sum(r['final_active']==0 for r in rows))
    assert totals==dict(cases=48,blocked=24,direct_blocked=8,delegated_blocked=16,rescued=24,
                        published_before_observation=24,late_blocked=48,old_nested=48,new_late=48,empty_final=48)
    with a.out.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['run','record']+list(rows[0])+['total_'+k for k in totals],lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run),record='case',**r))
        writer.writerow(dict(run=str(a.run),record='module-result',total_cases=48))
        writer.writerow(dict(run=str(a.run),record='derived-totals',**{'total_'+k:v for k,v in totals.items()}))
    assert a.out.stat().st_size<=1_000_000
    print(f'48 KVM cases plus module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__=='__main__':
    main()
