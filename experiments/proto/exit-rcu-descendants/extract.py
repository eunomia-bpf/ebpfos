#!/usr/bin/env python3
"""Extract the complete native case history and the failed Kbuild attempt."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--failed-run', type=Path, required=True)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('36', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) callbacks=(\d+) status=(\w+)', raw) == [('36', '84', 'pass')]
    pattern = r'(?<=cb1_que)\[    3\.138604\] clocksource: Watchdog remote CPU 3 read timed out\r\n(?=ued_ns=2719048449)'
    found = list(re.finditer(pattern, raw))
    assert len(found) == 1
    fragment = found[0].group()
    assert re.findall(r'PX1_ROW index=(\d+)', raw[:found[0].start()])[-1] == '14'
    parsed = raw.replace(fragment, '', 1)
    rows = []
    stages = ('joined', 'dead', 'after_gp', 'held', 'after_barrier', 'drained')
    event_fields = ('queued_ns', 'begin_ns', 'end_ns', 'cpu', 'softirq', 'in_task', 'preempt', 'irq_disabled', 'payload', 'payload_ok')
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 125
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        depth, hold, repeat = (r[k] for k in ('depth', 'hold_ms', 'repeat'))
        assert depth in (1, 2, 4) and hold in (0, 3, 20) and repeat in range(4)
        assert r['index'] == (1, 2, 4).index(depth)*12+(0, 3, 20).index(hold)*4+repeat
        assert r['tid'] == r['opened_tid'] == r['release_tid'] > 0 and r['opens'] == 1
        assert r['private_fd'] >= 0 and r['parent_fd_result'] == -1 and r['parent_fd_errno'] == 9
        assert r['release_mm_null'] == r['release_pf_exiting'] == 1 and r['errors'] == 0
        assert r['dead_polls'] >= 1 and 2 <= r['barriers'] <= 6
        for key in ('enqueued', 'started', 'finished'):
            values = [r[s+'_'+key] for s in stages]
            assert values == sorted(values) and all(0 <= v <= depth for v in values)
        for s in stages[1:]:
            assert r[s+'_state'] == 128 and r[s+'_on_cpu'] == 0
        assert r['dead_enqueued'] >= 1
        assert r['drained_enqueued'] == r['drained_started'] == r['drained_finished'] == depth
        times = [r[k] for k in ('trigger_ns', 'join_begin_ns', 'join_end_ns', 'joined_observed_ns',
                               'dead_observed_ns', 'gp_begin_ns', 'gp_end_ns', 'after_gp_observed_ns',
                               'hold_begin_ns', 'hold_end_ns', 'held_observed_ns',
                               'barrier0_begin_ns', 'barrier0_end_ns', 'after_barrier_observed_ns')]
        assert times == sorted(times) and times[0] > 0
        assert r['trigger_ns'] < r['release_begin_ns'] <= r['cb0_queued_ns'] <= r['release_end_ns'] <= r['dead_observed_ns']
        assert r['hold_end_ns']-r['hold_begin_ns'] >= hold*1_000_000
        for i in range(4):
            pre = f'cb{i}_'
            if i >= depth:
                assert all(r[pre+k] == 0 for k in event_fields)
                continue
            assert 0 < r[pre+'queued_ns'] < r[pre+'begin_ns'] <= r[pre+'end_ns'] < r['drained_observed_ns']
            assert r[pre+'cpu'] in range(4) and r[pre+'softirq'] == 256 and r[pre+'in_task'] == 0
            assert r[pre+'preempt'] == 257 and r[pre+'irq_disabled'] == 0
            assert r[pre+'payload'] == (r['index']+1)*256+i and r[pre+'payload_ok'] == 1
            if i:
                assert r[f'cb{i-1}_begin_ns'] <= r[pre+'queued_ns'] <= r[f'cb{i-1}_end_ns'] < r[pre+'begin_ns']
        end = r['held_observed_ns']
        for i in range(6):
            pre = f'barrier{i}_'
            if i >= r['barriers']:
                assert all(r[pre+k] == 0 for k in ('begin_ns', 'end_ns', 'before_enqueued', 'after_finished'))
                continue
            assert end < r[pre+'begin_ns'] <= r[pre+'end_ns'] <= r['drained_observed_ns']
            assert 1 <= r[pre+'before_enqueued'] <= depth and 0 <= r[pre+'after_finished'] <= depth
            end = r[pre+'end_ns']
        last = r['barriers']-1
        # Extra barrier starts after the full chain's last return marker, so the
        # marker alone is never used to reclaim its still-executing callback.
        assert max(r[f'cb{i}_end_ns'] for i in range(depth)) < r[f'barrier{last}_begin_ns']
        r['pending_at_dead'] = depth-r['dead_finished']
        r['pending_after_gp'] = depth-r['after_gp_finished']
        r['pending_after_first_barrier'] = depth-r['after_barrier_finished']
        r['root_begins_after_gp'] = int(r['cb0_begin_ns'] > r['gp_end_ns'])
        r['callbacks_begin_after_gp'] = sum(r[f'cb{i}_begin_ns'] > r['gp_end_ns'] for i in range(depth))
        r['callbacks_begin_after_first_barrier'] = sum(r[f'cb{i}_begin_ns'] > r['barrier0_end_ns'] for i in range(depth))
        r['descendants_queued_after_dead'] = sum(r[f'cb{i}_queued_ns'] > r['dead_observed_ns'] for i in range(1, depth))
        r['join_ns'] = r['join_end_ns']-r['join_begin_ns']
        r['gp_ns'] = r['gp_end_ns']-r['gp_begin_ns']
        r['first_barrier_ns'] = r['barrier0_end_ns']-r['barrier0_begin_ns']
        r['drain_ns'] = r['drained_observed_ns']-r['barrier0_begin_ns']
        r['release_to_last_marker_ns'] = max(r[f'cb{i}_end_ns'] for i in range(depth))-r['release_begin_ns']
        rows.append(r)
    assert len(rows) == 36 and [r['index'] for r in rows] == list(range(36))
    records = [dict(run=str(a.run), record='case', **r) for r in rows]
    records.append(dict(run=str(a.run), record='console-reassembly', index=14, inserted_fragment_json=json.dumps(fragment)))
    failure = json.loads(gzip.decompress((a.failed_run/'failure.json.gz').read_bytes()))
    build = gzip.decompress((a.failed_run/'build.log.gz').read_bytes()).decode()
    assert failure['stage'] == 'native-Kbuild' and failure['returncode'] == 2 and failure['guest_ran'] is False
    assert 'macro "barrier" passed 1 arguments, but takes just 0' in build
    records.append(dict(run=str(a.failed_run), record='host-build-failure', returncode=2, guest_ran=0,
                        error_count=len(re.findall(r': error:', build)), failure_cause=failure['cause'], build_diagnostics_json=json.dumps(build)))
    records.extend([dict(run=str(a.run), record='client-result', total_cases=36, total_callbacks=84),
                    dict(run=str(a.run), record='module-result', total_cases=36)])
    totals = dict(total_cases=len(rows), total_callbacks=sum(r['depth'] for r in rows),
                  cases_pending_at_dead=sum(r['pending_at_dead'] > 0 for r in rows),
                  cases_pending_after_gp=sum(r['pending_after_gp'] > 0 for r in rows),
                  cases_pending_after_first_barrier=sum(r['pending_after_first_barrier'] > 0 for r in rows),
                  roots_begin_after_gp=sum(r['root_begins_after_gp'] for r in rows),
                  callbacks_begin_after_gp=sum(r['callbacks_begin_after_gp'] for r in rows),
                  callbacks_begin_after_first_barrier=sum(r['callbacks_begin_after_first_barrier'] for r in rows),
                  descendants_queued_after_dead=sum(r['descendants_queued_after_dead'] for r in rows),
                  total_barriers=sum(r['barriers'] for r in rows), total_errors=sum(r['errors'] for r in rows))
    print('Totals', totals)
    records.append(dict(run=str(a.run), record='derived-totals', **totals))
    for depth in (1, 2, 4):
        for hold in (0, 3, 20):
            sub = [r for r in rows if r['depth'] == depth and r['hold_ms'] == hold]
            g = dict(run=str(a.run), record='group', depth=depth, hold_ms=hold, total_cases=len(sub),
                     total_callbacks=sum(r['depth'] for r in sub),
                     cases_pending_after_gp=sum(r['pending_after_gp'] > 0 for r in sub),
                     cases_pending_after_first_barrier=sum(r['pending_after_first_barrier'] > 0 for r in sub),
                     min_barriers=min(r['barriers'] for r in sub), max_barriers=max(r['barriers'] for r in sub))
            records.append(g); print('Group', g)
    for k in ('join_ns', 'gp_ns', 'first_barrier_ns', 'drain_ns', 'release_to_last_marker_ns'):
        for depth in (1, 2, 4):
            v = [r[k] for r in rows if r['depth'] == depth]
            print(k, 'depth', depth, min(v), median(v), max(v))
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
