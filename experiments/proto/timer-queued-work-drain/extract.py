#!/usr/bin/env python3
"""Complete native timer-requeue records, with exact serial repairs."""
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
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('16', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) rcu_callbacks=(\d+) timer_callbacks=(\d+) work_callbacks=(\d+) status=(\w+)', raw) == [('16', '16', '16', '24', 'pass')]
    repairs = (
        r'(?<=drain_held_ti)\[    2\.635100\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r\n(?=mer_calls=1 drai)',
        r'(?<=mer_calls=1 drai)\[    2\.637705\] clocksource: CPU0      11029286858 < CPU2      11029286990 \(cycles\)\r\n(?=n_held_work_call)',
        r'(?<=n_held_work_call)\[    2\.640204\] tsc: Marking TSC unstable due to clocksource watchdog\r\n(?=s=1 drain_held_work_returns=0)',
    )
    parsed, notices = raw, []
    for pattern in repairs:
        found = list(re.finditer(pattern, raw)); assert len(found) == 1
        m = found[0]
        assert re.findall(r'PX1_ROW index=(\d+)', raw[:m.start()])[-1] == '3'
        parsed = parsed.replace(m.group(), '', 1)
        notices.append(dict(run=str(a.run), record='console-reassembly', index=3, inserted_fragment_json=json.dumps(m.group())))
    rows = []
    stages = ('parked', 'queued', 'held', 'stopped', 'draining', 'drain_held', 'joined', 'observed')
    event_fields = ('begin_ns', 'end_ns', 'tid', 'in_task', 'preempt', 'irq_disabled', 'rearm_result', 'rearm_pending')
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line: continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):]); assert len(pairs) == 203
        r = {k: int(v) for k, v in pairs}; assert len(r) == len(pairs), 'duplicate fields'
        mode, hold, repeat = (r[k] for k in ('mode', 'hold_ms', 'repeat'))
        assert mode in (0, 1) and hold in (3, 20) and repeat in range(4)
        assert r['index'] == mode*8+(3, 20).index(hold)*4+repeat
        assert r['root_work_result'] == r['timer_work_result'] == r['drain_result'] == 1
        assert r['arm_result'] == r['stop_result'] == r['join_result'] == r['overlap_errors'] == 0
        assert r['timer_softirq'] == 256 and r['timer_in_task'] == 0
        for s in stages[:6]:
            busy = 2 if s == 'parked' or (s in ('draining', 'drain_held') and mode == 0) else 3
            keys = ('work_busy', 'work_function', 'rcu_calls', 'timer_calls', 'work_calls', 'work_returns',
                    'state', 'on_cpu', 'waiters', 'task_matches', 'entry_retained', 'function_retained', 'gate_open', 'drain_done')
            assert tuple(r[s+'_'+k] for k in keys) == (busy, 1, 1, int(s != 'parked'), 1, 0, 2, 0, 1, 1, 1, 1, 0, 0)
            assert r[s+'_timer_pending'] == 0
            assert r[s+'_timer_function'] == int(s in ('parked', 'queued', 'held'))
        for s in ('draining', 'drain_held'):
            assert r[s+'_drain_state'] == 2 and r[s+'_drain_on_cpu'] == 0
        expected = 1 if mode == 0 else 2
        for s in stages[6:]:
            keys = ('timer_pending', 'timer_function', 'work_busy', 'work_function', 'rcu_calls', 'timer_calls',
                    'work_calls', 'work_returns', 'waiters', 'task_matches', 'entry_retained', 'function_retained', 'gate_open', 'drain_done')
            assert tuple(r[s+'_'+k] for k in keys) == (0, 0, 0, 1, 1, 1, expected, expected, 0, 0, 0, 0, 1, 1)
        for i in range(2):
            pre = f'work{i}_'
            if i >= expected:
                assert all(r[pre+k] == 0 for k in event_fields); continue
            assert 0 < r[pre+'begin_ns'] <= r[pre+'end_ns'] <= r['drain_end_ns']
            assert r[pre+'tid'] > 0 and r[pre+'in_task'] == 1
            assert all(r[pre+k] == 0 for k in ('preempt', 'irq_disabled', 'rearm_result', 'rearm_pending'))
        assert r['rcu_begin_ns'] <= r['work0_begin_ns'] <= r['parked_observed_ns']
        assert r['release_ns'] <= r['work0_end_ns'] <= r['drain_end_ns']
        if mode: assert r['work0_end_ns'] <= r['work1_begin_ns']
        timeline = [r[k] for k in ('root_queue_ns', 'barrier_begin_ns', 'barrier_end_ns', 'parked_observed_ns',
                                  'arm_begin_ns', 'arm_end_ns', 'queued_observed_ns', 'hold_begin_ns', 'hold_end_ns', 'held_observed_ns',
                                  'stop_begin_ns', 'stop_end_ns', 'stopped_observed_ns', 'drain_begin_ns', 'draining_observed_ns',
                                  'drain_hold_begin_ns', 'drain_hold_end_ns', 'drain_held_observed_ns', 'release_ns', 'join_begin_ns',
                                  'join_end_ns', 'joined_observed_ns', 'observe_begin_ns', 'observe_end_ns', 'observed_observed_ns')]
        assert timeline == sorted(timeline) and timeline[0] > 0
        assert r['root_queue_ns'] <= r['rcu_begin_ns'] <= r['rcu_end_ns'] <= r['barrier_end_ns']
        assert r['arm_begin_ns'] <= r['timer_begin_ns'] <= r['timer_end_ns'] <= r['queued_observed_ns']
        assert r['release_ns'] <= r['drain_end_ns'] <= r['join_end_ns']
        for name in ('hold', 'drain_hold', 'observe'):
            assert r[name+'_end_ns']-r[name+'_begin_ns'] >= hold*1_000_000
        # Post-join task state is retained as telemetry, not asserted to be final exit.
        for s in stages: assert r[s+'_on_cpu'] in (0, 1) and r[s+'_drain_on_cpu'] in (0, 1)
        r['barrier_ns'] = r['barrier_end_ns']-r['barrier_begin_ns']
        r['arm_to_timer_ns'] = r['timer_begin_ns']-r['arm_begin_ns']
        r['stop_ns'] = r['stop_end_ns']-r['stop_begin_ns']
        r['drain_ns'] = r['drain_end_ns']-r['drain_begin_ns']
        r['release_to_drain_end_ns'] = r['drain_end_ns']-r['release_ns']
        r['release_to_join_ns'] = r['join_end_ns']-r['release_ns']
        r['pending_invocation_removed'] = int(mode == 0)
        r['second_invocation_executed'] = int(mode == 1)
        rows.append(r)
    assert len(rows) == 16 and [r['index'] for r in rows] == list(range(16))
    totals = dict(total_cases=16, total_rcu_callbacks=sum(r['observed_rcu_calls'] for r in rows),
                  total_timer_callbacks=sum(r['observed_timer_calls'] for r in rows), total_work_callbacks=sum(r['observed_work_calls'] for r in rows),
                  accepted_timer_queues=sum(r['timer_work_result'] for r in rows),
                  pending_invocations_removed=sum(r['pending_invocation_removed'] for r in rows),
                  second_invocations_executed=sum(r['second_invocation_executed'] for r in rows), total_overlap_errors=sum(r['overlap_errors'] for r in rows))
    records = [dict(run=str(a.run), record='case', **r) for r in rows]+notices
    records.extend([dict(run=str(a.run), record='client-result', total_cases=16, total_rcu_callbacks=16, total_timer_callbacks=16, total_work_callbacks=24),
                    dict(run=str(a.run), record='module-result', total_cases=16), dict(run=str(a.run), record='derived-totals', **totals)])
    print('Totals', totals)
    for mode in (0, 1):
        sub = [r for r in rows if r['mode'] == mode]
        records.append(dict(run=str(a.run), record='group', mode=mode, total_cases=len(sub),
                            total_work_callbacks=sum(r['observed_work_calls'] for r in sub),
                            pending_invocations_removed=sum(r['pending_invocation_removed'] for r in sub),
                            second_invocations_executed=sum(r['second_invocation_executed'] for r in sub)))
        print('Mode', mode, 'post-join drain task pairs', sorted((r['joined_drain_state'], r['joined_drain_on_cpu']) for r in sub))
        for k in ('barrier_ns', 'arm_to_timer_ns', 'stop_ns', 'drain_ns', 'release_to_drain_end_ns', 'release_to_join_ns'):
            v = [r[k] for r in sub]; print(k, min(v), median(v), max(v))
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
