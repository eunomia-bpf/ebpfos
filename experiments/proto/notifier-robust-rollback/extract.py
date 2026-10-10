#!/usr/bin/env python3
"""Extract actual notifier return values, field snapshots and callback order."""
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
        assert len(pairs) == 56
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 64 and [r['index'] for r in rows] == list(range(64))
    assert len({(r['kind'],r['fail_at'],r['local_undo'],r['undo_fail_at']) for r in rows}) == 64
    for r in rows:
        kind, fail, own, undo_fail = (r[k] for k in ('kind','fail_at','local_undo','undo_fail_at'))
        assert kind in (0,1) and fail in range(4) and own in (0,1) and undo_fail in range(4)
        assert r['index'] == kind*32+fail*8+own*4+undo_fail
        # Replay field effects independently and compare each raw step, plus
        # the recorded forward-failure and compensation-failure snapshots.
        state, up, down = [0]*3, [0]*3, [0]*3
        fail_state, undo_fail_state = [0]*3, [0]*3
        trace, self_undos, undo_failures = [], 0, 0
        for i in range(3 if fail == 3 else fail+1):
            before = state[i]
            state[i] += 1
            up[i] += 1
            rc = 1
            if i == fail:
                if own:
                    state[i] -= 1
                    self_undos += 1
                fail_state = state[:]
                rc = 32774  # notifier_from_errno(-EIO)
            trace.append((i,before,state[i],rc))
        if fail != 3:
            for i in range(fail):
                before = state[i]
                down[i] += 1
                if i == undo_fail:
                    undo_failures += 1
                    undo_fail_state = state[:]
                    trace.append((10+i,before,state[i],32785))  # -EBUSY
                    break
                state[i] -= 1
                trace.append((10+i,before,state[i],1))
        assert r['steps'] == len(trace)
        trace += [(99,0,0,0)]*(6-len(trace))
        for i, expected in enumerate(trace):
            assert tuple(r[k+str(i)] for k in ('code','before','after','step_rc')) == expected
        for i in range(3):
            for key, expected in (('state',state),('apply',up),('undo',down),
                                  ('fail_state',fail_state),('undo_fail_state',undo_fail_state)):
                assert r[key+str(i)] == expected[i], (key,i,r)
        assert r['self_undos'] == self_undos and r['undo_failures'] == undo_failures
        assert r['undo_failure_rc'] == (32785 if undo_failures else 0)
        assert r['rc'] == (1 if fail == 3 else 32774)
        assert r['decoded_errno'] == (0 if fail == 3 else -5)
        assert r['dirty'] == sum(x != 0 for x in state)
        assert r['empty_head'] == 1 and r['errors'] == 0
        assert 0 < r['begin_ns'] <= r['end_ns'] and r['call_ns'] == r['end_ns']-r['begin_ns']
        r['forward_failed'] = int(fail != 3)
        r['retained_failed_fields'] = r['dirty'] if fail != 3 else 0
        r['restored_on_failure'] = int(fail != 3 and not r['dirty'])
        r['failing_callback_retained'] = int(fail != 3 and state[fail] != 0)
        r['skipped_compensators'] = fail-sum(down) if fail != 3 else 0
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=64 status=pass' in summaries[0]
    totals = dict(cases=len(rows), forward_failed=sum(r['forward_failed'] for r in rows),
                  succeeded=sum(not r['forward_failed'] for r in rows),
                  restored_failures=sum(r['restored_on_failure'] for r in rows),
                  unrestored_failures=sum(r['forward_failed'] and r['dirty'] != 0 for r in rows),
                  applies=sum(sum(r['apply'+str(i)] for i in range(3)) for r in rows),
                  compensation_calls=sum(sum(r['undo'+str(i)] for i in range(3)) for r in rows),
                  self_undos=sum(r['self_undos'] for r in rows),
                  undo_failures=sum(r['undo_failures'] for r in rows),
                  retained_failed_fields=sum(r['retained_failed_fields'] for r in rows),
                  skipped_compensators=sum(r['skipped_compensators'] for r in rows))
    assert totals == dict(cases=64, forward_failed=48, succeeded=16, restored_failures=18,
                          unrestored_failures=30, applies=144, compensation_calls=44,
                          self_undos=24, undo_failures=12, retained_failed_fields=40,
                          skipped_compensators=4), totals
    columns = ['run','record']+list(rows[0])+['total_'+k for k in totals]
    with a.out.open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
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
