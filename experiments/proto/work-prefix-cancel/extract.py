#!/usr/bin/env python3
"""Native consumed prefixes and cancelled successors; complete serial records."""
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
    assert re.findall(r'PX1_CLIENT cases=(\d+) rcu_callbacks=(\d+) timer_callbacks=(\d+) work_callbacks=(\d+) status=(\w+)', raw) == [('24', '24', '24', '36', 'pass')]
    repairs = (
        (0, r'(?<=observe_begin_ns=7577915)\[    1\.275971\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r\n(?=90 observe_end_ns=760948700)'),
        (1, r'(?<=observed_timer_calls=1 obs)\[    1\.422228\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r\n(?=erved_work_calls)'),
        (1, r'(?<=erved_work_calls)\[    1\.423023\] clocksource: CPU1       4919526280 < CPU0       4919528392 \(cycles\)\r\n(?==1 observed_work)'),
        (1, r'(?<==1 observed_work)\[    1\.423023\] tsc: Marking TSC unstable due to clocksource watchdog\r\n(?=_returns=1 observed_state=1026)'),
    )
    parsed, notices = raw, []
    for case, pattern in repairs:
        found = list(re.finditer(pattern, raw)); assert len(found) == 1
        m = found[0]
        assert re.findall(r'PX1_ROW index=(\d+)', raw[:m.start()])[-1] == str(case)
        parsed = parsed.replace(m.group(), '', 1)
        notices.append(dict(run=str(a.run), record='console-reassembly', index=case, inserted_fragment_json=json.dumps(m.group())))
    rows = []
    stages = ('parked', 'queued', 'held', 'stopped', 'draining', 'drain_held', 'joined', 'observed')
    event_fields = ('begin_ns', 'end_ns', 'tid', 'in_task', 'preempt', 'irq_disabled', 'rearm_result', 'rearm_pending', 'prefix_result', 'prefix_ns', 'suffix_result', 'suffix_ns')
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line: continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):]); assert len(pairs) == 240
        r = {k: int(v) for k, v in pairs}; assert len(r) == len(pairs), 'duplicate fields'
        mode, hold, repeat = (r[k] for k in ('mode', 'hold_ms', 'repeat'))
        assert mode in (0, 1) and hold in (3, 20) and repeat in range(2)
        assert r['index'] == mode*12+(1, 7, 64).index(r['width'])*4+(3, 20).index(hold)*2+repeat
        width = r['width']; assert width in (1, 7, 64)
        assert r['read_fd'] >= 0 and r['eof'] == 1 and r['history_errors'] == 0
        assert r['residual_bytes'] == (2*width if mode == 0 else 0)
        assert r['root_work_result'] == r['timer_work_result'] == r['drain_result'] == 1
        assert r['arm_result'] == r['stop_result'] == r['join_result'] == r['overlap_errors'] == 0
        assert r['timer_softirq'] == 256 and r['timer_in_task'] == 0
        for s in stages[:6]:
            busy = 2 if s == 'parked' or (s in ('draining', 'drain_held') and mode == 0) else 3
            keys = ('work_busy', 'work_function', 'rcu_calls', 'timer_calls', 'work_calls', 'work_returns',
                    'state', 'on_cpu', 'waiters', 'task_matches', 'entry_retained', 'function_retained', 'gate_open', 'drain_done')
            assert tuple(r[s+'_'+k] for k in keys) == (busy, 1, 1, int(s != 'parked'), 1, 0, 2, 0, 1, 1, 1, 1, 0, 0)
            assert (r[s+'_consumed_bytes'], r[s+'_read_calls'], r[s+'_content_errors']) == (width, 1, 0)
            assert r[s+'_timer_pending'] == 0
            assert r[s+'_timer_function'] == int(s in ('parked', 'queued', 'held'))
        for s in ('draining', 'drain_held'):
            assert r[s+'_drain_state'] == 2 and r[s+'_drain_on_cpu'] == 0
        expected = 1 if mode == 0 else 2
        for s in stages[6:]:
            keys = ('timer_pending', 'timer_function', 'work_busy', 'work_function', 'rcu_calls', 'timer_calls',
                    'work_calls', 'work_returns', 'waiters', 'task_matches', 'entry_retained', 'function_retained', 'gate_open', 'drain_done')
            assert tuple(r[s+'_'+k] for k in keys) == (0, 0, 0, 1, 1, 1, expected, expected, 0, 0, 0, 0, 1, 1)
            assert (r[s+'_consumed_bytes'], r[s+'_read_calls'], r[s+'_content_errors']) == (2*width*expected, 2*expected, 0)
        for i in range(2):
            pre = f'work{i}_'
            if i >= expected:
                assert all(r[pre+k] == 0 for k in event_fields); continue
            assert 0 < r[pre+'begin_ns'] <= r[pre+'end_ns'] <= r['drain_end_ns']
            assert r[pre+'prefix_result'] == r[pre+'suffix_result'] == width
            assert r[pre+'begin_ns'] <= r[pre+'prefix_ns'] <= r[pre+'suffix_ns'] <= r[pre+'end_ns']
            assert r[pre+'tid'] > 0 and r[pre+'in_task'] == 1
            assert all(r[pre+k] == 0 for k in ('preempt', 'irq_disabled', 'rearm_result', 'rearm_pending'))
        assert r['rcu_begin_ns'] <= r['work0_begin_ns'] <= r['parked_observed_ns']
        assert r['work0_prefix_ns'] <= r['parked_observed_ns']
        assert r['release_ns'] <= r['work0_suffix_ns'] <= r['work0_end_ns'] <= r['drain_end_ns']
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
        r['prefix_retention_ns'] = r['work0_suffix_ns']-r['work0_prefix_ns']
        r['input_bytes'] = 4*width
        r['pending_invocation_removed'] = int(mode == 0)
        r['second_invocation_executed'] = int(mode == 1)
        rows.append(r)
    assert len(rows) == 24 and [r['index'] for r in rows] == list(range(24))
    totals = dict(total_cases=24, total_rcu_callbacks=sum(r['observed_rcu_calls'] for r in rows),
                  total_timer_callbacks=sum(r['observed_timer_calls'] for r in rows), total_work_callbacks=sum(r['observed_work_calls'] for r in rows),
                  accepted_timer_queues=sum(r['timer_work_result'] for r in rows),
                  pending_invocations_removed=sum(r['pending_invocation_removed'] for r in rows),
                  second_invocations_executed=sum(r['second_invocation_executed'] for r in rows), total_overlap_errors=sum(r['overlap_errors'] for r in rows),
                  total_kernel_reads=sum(r['observed_read_calls'] for r in rows),
                  total_consumed_bytes=sum(r['observed_consumed_bytes'] for r in rows),
                  total_residual_bytes=sum(r['residual_bytes'] for r in rows),
                  total_input_bytes=sum(r['input_bytes'] for r in rows),
                  total_content_errors=sum(r['observed_content_errors'] for r in rows), total_eof=sum(r['eof'] for r in rows))
    interrupted = Path('results/px1-work-prefix-cancel-20261010a')
    interruption = json.loads(gzip.decompress((interrupted/'interruption.json.gz').read_bytes()))
    assert interruption['status'] == 'interrupted-no-guest-evidence' and not interruption['console_present']
    assert not (interrupted/'console.log.gz').exists()
    assert gzip.decompress((interrupted/'build.log.gz').read_bytes()) == b''
    assert gzip.decompress((interrupted/'runner.log.gz').read_bytes()) == b''
    diagnostic = json.loads(gzip.decompress((a.run/'extraction-attempt.json.gz').read_bytes()))
    records = [dict(run=str(a.run), record='case', **r) for r in rows]+notices+[dict(run=str(a.run), record='extraction-diagnostic', completed_guest_cases=24, diagnostic_json=json.dumps(diagnostic, sort_keys=True)), dict(run=str(interrupted), record='interrupted-attempt', completed_guest_cases=0, diagnostic_json=json.dumps(interruption, sort_keys=True))]
    records.extend([dict(run=str(a.run), record='client-result', total_cases=24, total_rcu_callbacks=24, total_timer_callbacks=24, total_work_callbacks=36),
                    dict(run=str(a.run), record='module-result', total_cases=24), dict(run=str(a.run), record='derived-totals', **totals)])
    print('Totals', totals)
    for mode in (0, 1):
        sub = [r for r in rows if r['mode'] == mode]
        records.append(dict(run=str(a.run), record='group', mode=mode, total_cases=len(sub),
                            total_work_callbacks=sum(r['observed_work_calls'] for r in sub),
                            pending_invocations_removed=sum(r['pending_invocation_removed'] for r in sub),
                            second_invocations_executed=sum(r['second_invocation_executed'] for r in sub)))
        print('Mode', mode, 'post-join drain task pairs', sorted((r['joined_drain_state'], r['joined_drain_on_cpu']) for r in sub))
        for k in ('barrier_ns', 'arm_to_timer_ns', 'stop_ns', 'drain_ns', 'release_to_drain_end_ns', 'release_to_join_ns', 'prefix_retention_ns'):
            v = [r[k] for r in sub]; print(k, min(v), median(v), max(v))
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
