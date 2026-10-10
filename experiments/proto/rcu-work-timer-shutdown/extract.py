#!/usr/bin/env python3
"""Extract native producer/drain observations without dropping the serial notice."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('24', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) rcu_callbacks=(\d+) work_callbacks=(\d+) timer_callbacks=(\d+) status=(\w+)', raw) == [('24', '24', '24', '0', 'pass')]
    pattern = r'(?<=stopped_task_)\[    3\.104600\] clocksource: Watchdog remote CPU 3 read timed out\r\n(?=matches=1 stopped_entry_retained=1)'
    notices = list(re.finditer(pattern, raw))
    assert len(notices) == 1
    fragment = notices[0].group()
    assert re.findall(r'PX1_ROW index=(\d+)', raw[:notices[0].start()])[-1] == '4'
    parsed = raw.replace(fragment, '', 1)
    rows = []
    stages = ('before_root', 'parked', 'held', 'stopped', 'after_cancel', 'observed', 'cleaned')
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 157
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        mode, hold, repeat = (r[k] for k in ('mode', 'hold_ms', 'repeat'))
        assert mode in (0, 1, 2) and hold in (3, 20) and repeat in range(4)
        assert r['index'] == mode*8+(3, 20).index(hold)*4+repeat
        assert r['initial_arm_result'] == r['early_cancel_result'] == r['cancel_result'] == r['rearm_result'] == 0
        assert r['rcu_softirq'] == 256 and r['rcu_in_task'] == 0 and r['queue_work_result'] == 1
        assert r['work_in_task'] == 1 and r['work_preempt'] == r['work_irq_disabled'] == 0 and r['worker_tid'] > 0
        before = 0 if mode == 2 else 1
        assert r['before_root_timer_pending'] == r['before_root_timer_function'] == before
        for k in ('rcu_calls', 'work_calls', 'work_returns', 'timer_calls', 'work_busy', 'waiters', 'gate_open'):
            assert r['before_root_'+k] == 0
        for s in ('parked', 'held', 'stopped'):
            keys = ('work_busy', 'work_function', 'rcu_calls', 'work_calls', 'work_returns', 'timer_calls',
                    'state', 'on_cpu', 'waiters', 'task_matches', 'entry_retained', 'function_retained', 'gate_open')
            assert tuple(r[s+'_'+k] for k in keys) == (2, 1, 1, 1, 0, 0, 2, 0, 1, 1, 1, 1, 0)
        assert r['parked_timer_pending'] == r['held_timer_pending'] == before
        assert r['parked_timer_function'] == r['held_timer_function'] == before
        pending = int(mode == 0)
        assert r['stopped_timer_pending'] == 0 and r['stopped_timer_function'] == pending
        assert r['rearm_pending'] == r['rearm_function'] == pending
        for s in ('after_cancel', 'observed', 'cleaned'):
            keys = ('work_busy', 'work_function', 'rcu_calls', 'work_calls', 'work_returns', 'timer_calls',
                    'waiters', 'task_matches', 'entry_retained', 'function_retained', 'gate_open')
            assert tuple(r[s+'_'+k] for k in keys) == (0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 1)
            assert r[s+'_timer_pending'] == r[s+'_timer_function'] == (0 if s == 'cleaned' else pending)
        assert r['cleanup_result'] == pending
        timeline = [r[k] for k in ('early_cancel_begin_ns', 'early_cancel_end_ns', 'before_root_observed_ns',
                                   'root_queue_begin_ns', 'root_queue_end_ns', 'barrier_begin_ns', 'barrier_end_ns',
                                   'parked_observed_ns', 'hold_begin_ns', 'hold_end_ns', 'held_observed_ns',
                                   'stopped_observed_ns', 'release_ns', 'cancel_begin_ns', 'cancel_end_ns',
                                   'after_cancel_observed_ns', 'observe_begin_ns', 'observe_end_ns',
                                   'observed_observed_ns', 'cleanup_begin_ns', 'cleanup_end_ns', 'cleaned_observed_ns')]
        assert timeline == sorted(timeline) and timeline[0] > 0
        assert r['root_queue_begin_ns'] <= r['rcu_begin_ns'] <= r['rcu_end_ns'] <= r['barrier_end_ns']
        assert r['rcu_begin_ns'] <= r['work_begin_ns'] <= r['parked_observed_ns']
        assert r['release_ns'] <= r['rearm_begin_ns'] <= r['rearm_end_ns'] <= r['work_end_ns'] <= r['cancel_end_ns']
        if mode == 2:
            assert r['pre_shutdown_result'] == 1 and r['stop_result'] == -1
            assert r['early_cancel_end_ns'] <= r['pre_shutdown_begin_ns'] <= r['pre_shutdown_end_ns'] <= r['before_root_observed_ns']
            assert r['stop_begin_ns'] == r['stop_end_ns'] == 0
        else:
            assert r['pre_shutdown_result'] == -1 and r['pre_shutdown_begin_ns'] == r['pre_shutdown_end_ns'] == 0
            assert r['stop_result'] == 1 and r['held_observed_ns'] <= r['stop_begin_ns'] <= r['stop_end_ns'] <= r['stopped_observed_ns']
        for s in stages:
            assert r[s+'_on_cpu'] in (0, 1)
        for name in ('hold', 'observe'):
            assert r[name+'_end_ns']-r[name+'_begin_ns'] >= hold*1_000_000
        r['barrier_ns'] = r['barrier_end_ns']-r['barrier_begin_ns']
        r['cancel_ns'] = r['cancel_end_ns']-r['cancel_begin_ns']
        r['timer_stop_ns'] = r['stop_end_ns']-r['stop_begin_ns'] if mode != 2 else r['pre_shutdown_end_ns']-r['pre_shutdown_begin_ns']
        r['release_to_work_marker_ns'] = r['work_end_ns']-r['release_ns']
        r['work_ns'] = r['work_end_ns']-r['work_begin_ns']
        r['rearm_ns'] = r['rearm_end_ns']-r['rearm_begin_ns']
        r['marker_inside_cancel_interval'] = int(r['cancel_begin_ns'] <= r['work_end_ns'] <= r['cancel_end_ns'])
        rows.append(r)
    assert len(rows) == 24 and [r['index'] for r in rows] == list(range(24))
    records = [dict(run=str(a.run), record='case', **r) for r in rows]
    records.append(dict(run=str(a.run), record='console-reassembly', index=4, inserted_fragment_json=json.dumps(fragment)))
    records.extend([dict(run=str(a.run), record='client-result', total_cases=24, total_rcu_callbacks=24, total_work_callbacks=24, total_timer_callbacks=0),
                    dict(run=str(a.run), record='module-result', total_cases=24)])
    totals = dict(total_cases=len(rows), total_rcu_callbacks=sum(r['cleaned_rcu_calls'] for r in rows),
                  total_work_callbacks=sum(r['cleaned_work_calls'] for r in rows), total_timer_callbacks=sum(r['cleaned_timer_calls'] for r in rows),
                  pending_after_work_drain=sum(r['after_cancel_timer_pending'] for r in rows),
                  suppressed_rearms=sum(not r['rearm_pending'] for r in rows),
                  work_after_pre_shutdown=sum(r['mode'] == 2 and r['cleaned_work_calls'] == 1 for r in rows),
                  marker_inside_cancel_intervals=sum(r['marker_inside_cancel_interval'] for r in rows))
    records.append(dict(run=str(a.run), record='derived-totals', **totals)); print('Totals', totals)
    for mode in (0, 1, 2):
        sub = [r for r in rows if r['mode'] == mode]
        g = dict(run=str(a.run), record='group', mode=mode, total_cases=len(sub),
                 pending_after_work_drain=sum(r['after_cancel_timer_pending'] for r in sub),
                 total_work_callbacks=sum(r['cleaned_work_calls'] for r in sub),
                 suppressed_rearms=sum(not r['rearm_pending'] for r in sub))
        records.append(g); print('Group', g)
        for k in ('barrier_ns', 'timer_stop_ns', 'cancel_ns', 'rearm_ns', 'release_to_work_marker_ns', 'work_ns'):
            v = [r[k] for r in sub]; print(k, min(v), median(v), max(v))
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
