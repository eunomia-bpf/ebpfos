#!/usr/bin/env python3
"""Extract native completion state and compare waits with unchanged controls."""
import argparse
import csv
import gzip
from pathlib import Path
import re

MAX = 4294967295


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run / 'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=(-?\d+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 36, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 512
    assert [(r['index'], r['attempt']) for r in rows] == [(i, j) for i in range(128) for j in range(4)]
    constant = ('method', 'mode', 'consume', 'timeout_ms', 'repeat', 'timeout_jiffies',
                'initial_done', 'pre_result', 'before_done', 'selected_done', 'ready_old',
                'ready_selected', 'successes', 'old_final', 'new_final', 'final_active',
                'empty_old', 'empty_new', 'reset_old', 'reset_new', 'errors',
                'transfer_begin_ns', 'transfer_end_ns', 'transfer_ns')
    for index in range(128):
        group = rows[index * 4:index * 4 + 4]
        r = group[0]
        for other in group[1:]:
            assert all(r[k] == other[k] for k in constant)
        method, mode, consume, delay, repeat = (r[k] for k in ('method', 'mode', 'consume', 'timeout_ms', 'repeat'))
        assert method in range(4) and mode in range(4) and consume in (0, 1)
        assert delay in (3, 12) and repeat in (0, 1)
        assert index == method * 32 + mode * 8 + consume * 4 + (delay == 12) * 2 + repeat
        initial = (0, 1, 3, MAX)[mode]
        before = initial - int(consume and 0 < initial < MAX)
        selected = int(bool(before)) if method == 2 else 0 if method == 3 else before
        assert r['initial_done'] == initial and r['pre_result'] == int(consume and initial != 0)
        assert r['before_done'] == before and r['selected_done'] == selected
        assert r['ready_old'] == int(bool(before)) and r['ready_selected'] == int(bool(selected))
        assert r['timeout_jiffies'] > 0
        expected = selected
        for o in group:
            assert o['wait_before'] == expected and o['ready_before'] == int(bool(expected))
            assert o['remaining'] == (r['timeout_jiffies'] if expected else 0)
            assert o['success'] == int(bool(expected))
            if 0 < expected < MAX:
                expected -= 1
            assert o['wait_after'] == expected and o['ready_after'] == int(bool(expected))
            assert o['queue_empty'] == 1
            assert 0 < o['transfer_begin_ns'] <= o['transfer_end_ns'] <= o['wait_begin_ns'] <= o['wait_end_ns']
            assert o['transfer_ns'] == o['transfer_end_ns'] - o['transfer_begin_ns']
            assert o['wait_ns'] == o['wait_end_ns'] - o['wait_begin_ns']
        assert r['successes'] == sum(o['success'] for o in group)
        assert r['final_active'] == expected
        assert r['old_final'] == (before if method else expected)
        assert r['new_final'] == (expected if method else 0)
        assert r['empty_old'] == r['empty_new'] == 1
        assert r['reset_old'] == r['reset_new'] == r['errors'] == 0
    controls = {(r['mode'], r['consume'], r['timeout_ms'], r['repeat'], r['attempt']): r
                for r in rows if r['method'] == 0}
    for r in rows:
        baseline = controls[tuple(r[k] for k in ('mode', 'consume', 'timeout_ms', 'repeat', 'attempt'))]
        r['baseline_success'] = baseline['success']
        r['baseline_wait_after'] = baseline['wait_after']
        r['differs_success'] = int(r['success'] != baseline['success'])
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=128 waits=512 status=pass' in summaries[0]
    groups = [rows[i:i + 4] for i in range(0, len(rows), 4)]
    totals = dict(cases=128, waits=512, successes=sum(r['success'] for r in rows),
                  expired=sum(not r['success'] for r in rows),
                  changed_cases=sum(any(r['differs_success'] for r in g) for g in groups),
                  changed_waits=sum(r['differs_success'] for r in rows),
                  persistent_final=sum(g[0]['final_active'] == MAX for g in groups),
                  empty_cases=sum(g[0]['empty_old'] and g[0]['empty_new'] for g in groups))
    assert totals == dict(cases=128, waits=512, successes=132, expired=380,
                          changed_cases=36, changed_waits=92, persistent_final=16, empty_cases=128)
    fields = ['run', 'record'] + list(rows[0]) + ['total_' + k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='wait', **r))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=128, total_waits=512))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_' + k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'512 native waits, module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
