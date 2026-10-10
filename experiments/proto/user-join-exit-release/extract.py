#!/usr/bin/env python3
"""Native exit release, both grace periods, and the withdrawn first read order."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import re
from statistics import median


def extract(run, order):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('24', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) paused=(\d+) controls=(\d+) user_joins=(\d+) callbacks=(\d+) first_graces=(\d+) second_graces=(\d+) status=(\w+)', raw) == [('24', '12', '12', '24', '24', '24', '24', 'pass')]
    parsed, notices = raw, []
    specs = (
        (2, r'(?<=dead_rcu_depth=0 d)\[    2\.727708\] clocksource: Watchdog remote CPU 2 read timed out\r\n(?=ead_gate_open=1 dead_waiters=0)'),
        (23, r'(?<=opens=1 add_task_ref=1 privat)\[    6\.026769\] client \(73\) used greatest stack depth: 13688 bytes left\r\n(?=e_fd=6 parent_fd_result=-1)'),
    )
    for index, pattern in specs:
        found = list(re.finditer(pattern, raw))
        assert len(found) <= 1
        for m in found:
            assert re.findall(r'PX1_ROW index=(\d+)', raw[:m.start()])[-1] == str(index)
            parsed = parsed.replace(m.group(), '', 1)
            notices.append(dict(run=str(run), record='console-reassembly', index=index,
                                inserted_fragment_json=json.dumps(m.group())))
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 162
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        rows.append(r)
    assert len(rows) == 24 and [r['index'] for r in rows] == list(range(24))
    stages = ('attached', 'joined', 'before_gp', 'after_gp', 'held', 'dead', 'after_second_gp')
    for r in rows:
        pause, hold, repeat = (r[k] for k in ('paused', 'hold_ms', 'repeat'))
        assert pause in (0, 1) and hold in (3, 20) and repeat in range(6)
        assert r['index'] == pause*12+(3, 20).index(hold)*6+repeat
        assert r['tid'] == r['opened_tid'] > 0 and r['opens'] == r['add_task_ref'] == r['user_done'] == 1
        assert r['private_fd'] >= 0 and r['parent_fd_result'] == -1 and r['parent_fd_errno'] == errno.EBADF
        for stage in stages:
            p = stage+'_'
            assert r[p+'calls'] in (0, 1) and r[p+'returns'] in (0, 1)
            assert r[p+'on_cpu'] in (0, 1) and r[p+'waiters'] in (0, 1)
            assert r[p+'rcu_depth'] == 0
        for name in ('calls', 'returns', 'nvcsw', 'callback_begin_ns', 'callback_end_ns'):
            values = [r[s+'_'+name] for s in stages]
            assert values == sorted(values), (r['index'], name, values)
        assert r['attached_calls'] == r['attached_returns'] == r['attached_gate_open'] == r['attached_waiters'] == 0
        if pause:
            keys = ('state', 'on_cpu', 'calls', 'returns', 'callback_tid', 'in_task', 'mm_null', 'pf_exiting', 'rcu_depth', 'gate_open', 'waiters', 'task_matches', 'entry_retained', 'function_retained')
            expected = (2, 0, 1, 0, r['tid'], 1, 1, 1, 0, 0, 1, 1, 1, 1)
            for stage in ('before_gp', 'after_gp', 'held'):
                assert tuple(r[stage+'_'+k] for k in keys) == expected, (r['index'], stage, 'retained exit release')
            assert r['held_callback_begin_ns'] < r['first_gp_begin_ns'] < r['first_gp_end_ns'] < r['release_ns'] < r['dead_callback_end_ns']
        else:
            assert all(r[s+'_waiters'] == 0 for s in stages)
            assert r['dead_callback_end_ns'] < r['release_ns']
        keys = ('state', 'on_cpu', 'calls', 'returns', 'callback_tid', 'in_task', 'mm_null', 'pf_exiting', 'rcu_depth', 'gate_open', 'waiters', 'task_matches', 'entry_retained', 'function_retained')
        expected = (128, 0, 1, 1, r['tid'], 1, 1, 1, 0, 1, 0, 0, 0, 0)
        for stage in ('dead', 'after_second_gp'):
            assert tuple(r[stage+'_'+k] for k in keys) == expected, (r['index'], stage, 'saved terminal sample')
        timeline = [r[k] for k in ('body_begin_ns', 'attached_observed_ns', 'trigger_begin_ns', 'trigger_end_ns',
                                  'join_begin_ns', 'join_end_ns', 'joined_observed_ns', 'before_gp_observed_ns',
                                  'first_gp_begin_ns', 'first_gp_end_ns', 'after_gp_observed_ns',
                                  'hold_begin_ns', 'hold_end_ns', 'held_observed_ns', 'release_ns',
                                  'dead_wait_begin_ns', 'dead_observed_ns', 'dead_wait_end_ns',
                                  'second_gp_begin_ns', 'second_gp_end_ns', 'after_second_gp_observed_ns')]
        assert timeline == sorted(timeline) and timeline[0] > 0
        assert r['trigger_begin_ns'] <= r['body_end_ns'] <= r['join_end_ns']
        assert r['body_end_ns'] <= r['dead_callback_begin_ns'] < r['dead_callback_end_ns'] <= r['dead_observed_ns']
        for name in ('body', 'trigger', 'join', 'hold', 'first_gp', 'dead_wait', 'second_gp'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['hold_ns'] >= hold*1_000_000 and r['dead_polls'] >= 1 and r['case_errors'] == 0
        r['first_gp_while_release_active'] = int(pause)
        r['callback_ns'] = r['dead_callback_end_ns']-r['dead_callback_begin_ns']
        r['join_to_callback_return_ns'] = r['dead_callback_end_ns']-r['join_end_ns']
        r['release_to_callback_return_ns'] = r['dead_callback_end_ns']-r['release_ns']
        r['release_to_terminal_sample_ns'] = r['dead_observed_ns']-r['release_ns']
    totals = dict(cases=24, paused=12, controls=12, user_joins=24,
                  callbacks=sum(r['dead_calls'] for r in rows), callback_returns=sum(r['dead_returns'] for r in rows),
                  first_graces=24, first_graces_with_active_release=sum(r['first_gp_while_release_active'] for r in rows),
                  second_graces=24, final_dead_off_cpu_samples=24, case_errors=sum(r['case_errors'] for r in rows))
    records = [dict(run=str(run), record='case', terminal_observation_order=order, **r) for r in rows]+notices
    records += [dict(run=str(run), record='client-result', **{'total_'+k: v for k, v in totals.items()}),
                dict(run=str(run), record='module-result', total_cases=24),
                dict(run=str(run), record='derived-totals', terminal_observation_order=order, **{'total_'+k: v for k, v in totals.items()})]
    audit = run/'source-audit-limit.json.gz'
    if audit.exists():
        info = json.loads(gzip.decompress(audit.read_bytes()))
        records.append(dict(run=str(run), record='source-audit-limit', guest_exit=info['guest_exit'],
                            total_cases=info['cases'], terminal_observation_order=order,
                            executed_failure=int(info['executed_failure']), limit_reason=info['reason']))
    print(run, totals)
    for pause in (0, 1):
        sub = [r for r in rows if r['paused'] == pause]
        print('paused', pause, 'post-join samples', sorted({(r['joined_state'], r['joined_on_cpu'], r['joined_calls'], r['joined_returns']) for r in sub}))
        for key in ('join_ns', 'first_gp_ns', 'hold_ns', 'callback_ns', 'join_to_callback_return_ns',
                    'release_to_callback_return_ns', 'release_to_terminal_sample_ns', 'dead_wait_ns', 'second_gp_ns'):
            values = [r[key] for r in sub]; print(key, min(values), median(values), max(values))
    return records


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--first-run', type=Path, required=True)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    records = extract(a.first_run, 'cpu-first-diagnostic')+extract(a.run, 'state-first')
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
