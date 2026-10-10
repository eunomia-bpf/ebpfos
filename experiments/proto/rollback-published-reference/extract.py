#!/usr/bin/env python3
"""Extract the native KVM rollback/reference observations and intervals."""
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
    assert not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=(-?\d+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 37, (len(pairs), line)
        r = {k:int(v) for k,v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    assert len({tuple(r[k] for k in ('method','phase','hold_ms','repeat')) for r in rows}) == 48
    for r in rows:
        method, phase, hold, repeat = (r[k] for k in ('method','phase','hold_ms','repeat'))
        assert method in (0,1) and phase in (0,1,2) and hold in (3,20) and repeat in range(4)
        assert r['index'] == method*24+phase*8+(hold==20)*4+repeat
        abandoned = int(method == 1 and phase == 1)
        assert r['acquired_gen'] == (2 if phase == 1 else 1)
        assert r['owner_gen'] == 1 and r['owner_value'] == 100
        assert r['old_refs'] == 1+int(method == 1 and phase != 1)
        assert r['new_refs'] == 1+abandoned
        assert r['new_freed_after_drop'] == 1-abandoned
        assert r['new_refs_after_drop'] == abandoned
        assert r['used_gen'] == 1+abandoned and r['before'] == 100 and r['after'] == 101
        assert r['old_final'] == 101-abandoned and r['old_refs_final'] == 1
        assert r['old_free_value'] == r['old_final'] and r['new_free_value'] == 100+abandoned
        assert r['old_freed'] == r['new_freed'] == 1 and r['errors'] == 0
        assert 0 < r['publish_ns'] <= r['rollback_ns'] <= r['grace_begin_ns'] <= r['grace_end_ns']
        if phase == 0:
            assert 0 < r['acquired_ns'] <= r['publish_ns']
        elif phase == 1:
            assert r['publish_ns'] <= r['acquired_ns'] <= r['rollback_ns']
        else:
            assert r['grace_end_ns'] <= r['acquired_ns']
        assert r['grace_end_ns'] <= r['drop_begin_ns'] <= r['drop_end_ns'] <= r['use_begin_ns']
        assert r['use_begin_ns'] <= r['use_end_ns'] <= r['release_ns'] <= r['done_ns'] <= r['old_free_ns']
        assert r['grace_ns'] == r['grace_end_ns']-r['grace_begin_ns']
        assert r['candidate_retention_ns'] == r['new_free_ns']-r['drop_begin_ns'] >= 0
        if abandoned:
            assert r['release_ns'] <= r['new_free_ns'] <= r['done_ns']
        else:
            assert r['drop_begin_ns'] <= r['new_free_ns'] <= r['drop_end_ns']
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=48 status=pass' in summaries[0]
    totals = dict(cases=len(rows), saved_ref=sum(r['method']==1 for r in rows),
                  reload=sum(r['method']==0 for r in rows),
                  owner_restored=sum(r['owner_gen']==1 and r['owner_value']==100 for r in rows),
                  used_abandoned=sum(r['used_gen']==2 for r in rows),
                  freed_before_use=sum(r['new_freed_after_drop'] for r in rows),
                  old_writes=sum(r['old_final']==101 for r in rows),
                  candidate_writes=sum(r['new_free_value']==101 for r in rows),
                  old_freed=sum(r['old_freed'] for r in rows),
                  new_freed=sum(r['new_freed'] for r in rows))
    assert totals == dict(cases=48,saved_ref=24,reload=24,owner_restored=48,used_abandoned=8,
                          freed_before_use=40,old_writes=40,candidate_writes=8,old_freed=48,new_freed=48)
    with a.out.open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['run','record']+list(rows[0])+['total_'+k for k in totals], lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run),record='case',**r))
        writer.writerow(dict(run=str(a.run),record='module-result',total_cases=48))
        writer.writerow(dict(run=str(a.run),record='derived-totals',**{'total_'+k:v for k,v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'48 KVM cases plus module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
