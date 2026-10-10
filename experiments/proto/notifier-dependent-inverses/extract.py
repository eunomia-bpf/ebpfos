#!/usr/bin/env python3
"""Extract callback order and shared-word values from the KVM experiment."""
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
        assert len(pairs) == 49
        r = {k:int(v) for k,v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 64 and [r['index'] for r in rows] == list(range(64))
    assert len({tuple(r[k] for k in ('kind','effect','method','initial','factor','quotient')) for r in rows}) == 64
    for r in rows:
        kind, effect, method, initial, factor, q = (r[k] for k in ('kind','effect','method','initial','factor','quotient'))
        assert kind in (0,1) and effect in (0,1) and method in (0,1)
        assert initial in (0,17) and factor in (2,8) and q in (1,7)
        assert r['index'] == kind*32+effect*16+method*8+(initial==17)*4+(factor==8)*2+(q==7)
        d = factor*q
        assert r['delta'] == d
        value = initial
        trace = []
        for i in range(3):
            before = value
            if i == 0:
                value += d
            elif i == 1:
                value = value*factor if effect else value+factor
            trace.append((i,before,value,32774 if i==2 else 1))
        assert r['failure_value'] == value
        for i in ((1,0) if method else (0,1)):
            before = value
            if i == 0:
                assert value >= d
                value -= d
            elif effect:
                assert value % factor == 0
                value //= factor
            else:
                assert value >= factor
                value -= factor
            trace.append((10+i,before,value,1))
        for i, expected in enumerate(trace):
            observed = tuple(r[k+str(i)] for k in ('code','before','after','step_rc'))
            assert observed == expected, (r['index'],i,observed,expected)
        assert r['final'] == value
        assert r['residual'] == value-initial == ((factor-1)*q if effect and not method else 0)
        assert r['restored'] == int(value==initial)
        assert r['division_remainder'] == r['errors'] == 0
        assert r['rc'] == 32774 and r['decoded_errno'] == -5
        assert r['undo_rc0'] == r['undo_rc1'] == method  # Unused zero in native method.
        assert r['empty_head'] == 1 and r['steps'] == 5
        assert [r['apply'+str(i)] for i in range(3)] == [1,1,1]
        assert [r['undo'+str(i)] for i in range(3)] == [1,1,0]
        assert 0 < r['begin_ns'] <= r['end_ns'] and r['call_ns'] == r['end_ns']-r['begin_ns']
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=64 status=pass' in summaries[0]
    totals = dict(cases=len(rows), native=sum(r['method']==0 for r in rows),
                  reverse_controls=sum(r['method']==1 for r in rows),
                  additive=sum(r['effect']==0 for r in rows),
                  multiply=sum(r['effect']==1 for r in rows),
                  restored=sum(r['restored'] for r in rows),
                  residual_cases=sum(r['residual']!=0 for r in rows),
                  residual_sum=sum(r['residual'] for r in rows),
                  applies=sum(sum(r['apply'+str(i)] for i in range(3)) for r in rows),
                  undoes=sum(sum(r['undo'+str(i)] for i in range(3)) for r in rows),
                  successful_undo_returns=sum(sum(r['step_rc'+str(i)]==1 for i in (3,4)) for r in rows),
                  nonzero_remainders=sum(r['division_remainder']!=0 for r in rows))
    assert totals == dict(cases=64, native=32, reverse_controls=32, additive=32, multiply=32,
                          restored=48, residual_cases=16, residual_sum=256, applies=192,
                          undoes=128, successful_undo_returns=128, nonzero_remainders=0),totals
    with a.out.open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['run','record']+list(rows[0])+['total_'+k for k in totals], lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run),record='case',**r))
        writer.writerow(dict(run=str(a.run),record='module-result',total_cases=64))
        writer.writerow(dict(run=str(a.run),record='derived-totals',**{'total_'+k:v for k,v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'64 KVM cases plus module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
