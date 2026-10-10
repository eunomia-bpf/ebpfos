#!/usr/bin/env python3
"""Extract native growth/restore state, live queued output, failures and timings."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import re
from statistics import median

RING = ('ring_size', 'max_usage', 'nr_accounted', 'user_accounted', 'head', 'tail', 'slots', 'bytes', 'ring_changed')
WAIT = ('waiters', 'worker_waiters', 'task_state', 'on_cpu', 'worker_completed')
CACHE = ('cached', 'cache0_id', 'cache0_refs', 'cache1_id', 'cache1_refs')
BUFFER = ('offset', 'len', 'flags', 'refs', 'id', 'ops_retained')
STAGES = ('seed', 'grown', 'restored', 'grace', 'readout', 'retry', 'done')


def failures(build_run, timeout_run):
    records = []
    if build_run:
        log = gzip.decompress((build_run/'build.log.gz').read_bytes()).decode()
        assert 'frame size of 2280 bytes is larger than 2048 bytes' in log and '-Werror=frame-larger-than=' in log
        metadata = json.loads(gzip.decompress((build_run/'build-failure.json.gz').read_bytes()))
        assert metadata['returncode'] == 2 and not metadata['guest_ran']
        assert not (build_run/'console.log.gz').exists()
        records.append(dict(run=str(build_run), record='host-build-failure', failure_stage='native-module-build',
                            failure_reason='automatic-input-record-exceeds-native-frame-limit', frame_bytes=2280,
                            frame_limit_bytes=2048, command_exit=2, guest_ran=0, emitted_case_records=0, error_count=1))
    if timeout_run:
        log = gzip.decompress((timeout_run/'runner-timeout.log.gz').read_bytes()).decode()
        assert 'RuntimeError: KVM probe timed out' in log
        raw = gzip.decompress((timeout_run/'console.log.gz').read_bytes()).decode()
        assert 'terminating on signal 15' in raw
        assert not any(x in raw for x in ('PX1_ROW', 'PX1_FAIL', 'PX1_RESULT', 'PX1_CLIENT', 'PX1_EXIT', 'WARNING:', 'Oops:', 'kernel BUG'))
        records.append(dict(run=str(timeout_run), record='guest-timeout', failure_stage='runner-deadline',
                            failure_reason='observer-writer-reference-retained-through-drain', command_exit=1,
                            guest_ran=1, guest_completed=0, deadline_seconds=120, emitted_case_records=0, error_count=1))
    return records


def snapshot(r, stage, capacity, account, head, tail, buffers, mode, changed=0, initial=False, cached=0):
    expected = (capacity, capacity, capacity, account, head, tail, len(buffers), sum(b[1] for b in buffers), changed)
    assert tuple(r[stage+'_'+k] for k in RING) == expected, (r['index'], stage, 'ring')
    wait = (1, 1, 1, 0, 0) if initial and mode else (0, 0, -1, -1, int(bool(mode) and not initial))
    assert tuple(r[stage+'_'+k] for k in WAIT) == wait, (r['index'], stage, 'wait')
    cache = (cached, int(cached >= 1), int(cached >= 1), 2 if cached == 2 else 0, int(cached == 2))
    assert tuple(r[stage+'_'+k] for k in CACHE) == cache, (r['index'], stage, 'cache')
    for i in range(3):
        expected_buffer = buffers[i] if i < len(buffers) else (0,)*6
        keys = (stage+'_'+(k[:-9]+str(i)+'_retained' if k.endswith('_retained') else k+str(i)) for k in BUFFER)
        assert tuple(r[k] for k in keys) == expected_buffer, (r['index'], stage, i)


def passed(run):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) observations=(\d+) graces=(\d+) replacements=(\d+) status=(\w+)', raw) == [('36', '252', '36', '84', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) rejected=(\d+) controls_restored=(\d+) retries=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('36', '24', '12', '36', '327744', 'pass')]
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 311, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        rows.append(r)
    assert len(rows) == 36 and [r['index'] for r in rows] == list(range(36))
    for r in rows:
        mode, size, hold, repeat = (r[k] for k in ('mode', 'tail_bytes', 'hold_ms', 'repeat'))
        assert mode in (0, 1, 2) and size in (1, 7, 4096) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == mode*12+(1, 7, 4096).index(size)*4+(3, 20).index(hold)*2+repeat
        requested_write = (8192 if mode == 2 else 0)+size if mode else 0
        assert r['total_write'] == r['write_result'] == requested_write
        assert r['write_calls'] == r['write_returns'] == int(bool(mode)) and r['errors'] == 0
        assert (r['worker_pid'] > 0) if mode else r['worker_pid'] == 0
        assert r['growth_result'] == 16384 and r['growth_errno'] == 0
        assert r['restore_result'] == (-1 if mode else 8192) and r['restore_errno'] == (errno.EBUSY if mode else 0)
        assert r['retry_result'] == 8192 and r['retry_errno'] == 0
        account = r['seed_user_accounted']
        assert account >= 2
        original = ((0, 4096, 16, 1, 1, 1), (0, 4096, 16, 1, 2, 1))
        grown = original+((0, size, 16, 1, 0, 1),) if mode else original
        snapshot(r, 'seed', 2, account, 2, 0, original, mode, initial=True)
        snapshot(r, 'grown', 4, account+2, len(grown), 0, grown, mode, changed=1)
        capacity, charge = (4, account+2) if mode else (2, account)
        snapshot(r, 'restored', capacity, charge, len(grown), 0, grown, mode, changed=int(not mode))
        snapshot(r, 'grace', capacity, charge, len(grown), 0, grown, mode)
        remaining = grown[1:]
        snapshot(r, 'readout', capacity, charge, len(grown), 1, remaining, mode, cached=1)
        snapshot(r, 'retry', 2, account, len(remaining), 0, remaining, mode, changed=1, cached=1)
        snapshot(r, 'done', 2, account, len(remaining), len(remaining), (), mode, cached=2)
        for name in ('growth', 'hold', 'restore', 'grace', 'read', 'retry', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['hold_ns'] >= hold*1_000_000
        timeline = [r[k] for k in ('seed_observed_ns', 'growth_begin_ns', 'growth_end_ns', 'grown_observed_ns',
                                   'hold_begin_ns', 'hold_end_ns', 'restore_begin_ns', 'restore_end_ns', 'restored_observed_ns',
                                   'grace_begin_ns', 'grace_end_ns', 'grace_observed_ns', 'read_begin_ns', 'read_end_ns',
                                   'readout_observed_ns', 'retry_begin_ns', 'retry_end_ns', 'retry_observed_ns',
                                   'drain_begin_ns', 'drain_end_ns', 'done_observed_ns')]
        assert timeline[0] > 0 and timeline == sorted(timeline)
        if mode:
            assert r['write_ns'] == r['write_end_ns']-r['write_begin_ns'] > 0
            assert 0 < r['write_begin_ns'] <= r['seed_observed_ns'] < r['growth_begin_ns'] < r['write_end_ns'] <= r['grown_observed_ns']
        else:
            assert r['write_begin_ns'] == r['write_end_ns'] == r['write_ns'] == 0
        assert r['reader_first_bytes'] == 4096 and r['received_bytes'] == 8192+(size if mode else 0)
        assert r['eof'] == 1 and r['history_errors'] == 0
        r['initial_restore_rejected'] = int(bool(mode))
        r['original_capacity_after_retry'] = int(r['retry_ring_size'] == r['seed_ring_size'])
        r['new_tail_retained_after_retry'] = int(bool(mode))
        r['scalar_queue_counts_equal_after_retry'] = int(all(r['retry_'+k] == r['seed_'+k] for k in RING[:-1]))
        r['actual_ring_replacements'] = sum(r[s+'_ring_changed'] for s in STAGES)
        r['growth_to_worker_return_ns'] = r['write_end_ns']-r['growth_begin_ns'] if mode else 0
    totals = dict(cases=36, initial_restore_rejected=sum(r['initial_restore_rejected'] for r in rows), controls_restored=12,
                  retries=36, original_capacity_after_retry=sum(r['original_capacity_after_retry'] for r in rows),
                  new_tail_retained_after_retry=sum(r['new_tail_retained_after_retry'] for r in rows),
                  scalar_queue_counts_equal_after_retry=sum(r['scalar_queue_counts_equal_after_retry'] for r in rows),
                  write_calls=sum(r['write_calls'] for r in rows), write_returns=sum(r['write_returns'] for r in rows),
                  actual_ring_replacements=sum(r['actual_ring_replacements'] for r in rows), observations=252, graces=36,
                  reader_first_bytes=sum(r['reader_first_bytes'] for r in rows), received_bytes=sum(r['received_bytes'] for r in rows),
                  eof_pipes=sum(r['eof'] for r in rows), history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=36, initial_restore_rejected=24, controls_restored=12, retries=36,
                         original_capacity_after_retry=36, new_tail_retained_after_retry=24, scalar_queue_counts_equal_after_retry=8,
                         write_calls=24, write_returns=24, actual_ring_replacements=84, observations=252, graces=36,
                         reader_first_bytes=147456, received_bytes=327744, eof_pipes=36, history_errors=0)
    records = [dict(run=str(run), record='case', **r) for r in rows]
    records += [dict(run=str(run), record='client-result', total_cases=36, total_initial_restore_rejected=24,
                     total_controls_restored=12, total_retries=36, total_received_bytes=327744),
                dict(run=str(run), record='module-result', total_cases=36, total_observations=252,
                     total_graces=36, total_actual_ring_replacements=84),
                dict(run=str(run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()})]
    print(totals)
    for mode in range(3):
        subset = [r for r in rows if r['mode'] == mode]
        print('mode', mode, 'cases', len(subset))
        for name in ('growth_ns', 'restore_ns', 'retry_ns', 'grace_ns', 'growth_to_worker_return_ns', 'drain_ns'):
            print(name, min(r[name] for r in subset), median(r[name] for r in subset), max(r[name] for r in subset))
    return records


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--build-failure', type=Path)
    p.add_argument('--timeout-run', type=Path)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    records = failures(a.build_failure, a.timeout_run)+passed(a.run)
    fields = list(dict.fromkeys(k for record in records for k in record))
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader(); writer.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
