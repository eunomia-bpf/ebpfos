#!/usr/bin/env python3
"""Extract entered native writes, ring replacement and real wait-entry observations."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import re
from statistics import median

RING = ('ring_size', 'max_usage', 'nr_accounted', 'user_accounted', 'head', 'tail', 'slots', 'bytes', 'ring_changed')
WAIT = ('waiters', 'worker_waiters', 'entry_retained', 'function_retained', 'task_state', 'on_cpu', 'completed')
BUFFER = ('offset', 'len', 'flags', 'refs', 'id', 'ops_retained')


def rejoin(raw, specifications, run):
    parsed, notices = raw, []
    for index, pattern in specifications:
        matches = list(re.finditer(pattern, raw))
        assert len(matches) <= 1
        for match in matches:
            if index is not None:
                assert re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1] == str(index)
            parsed = parsed.replace(match.group(), '', 1)
            notices.append(dict(run=str(run), record='console-reassembly', index=index,
                                inserted_fragment_json=json.dumps(match.group()), console_reassemblies=1))
    return parsed, notices


def failed(run):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    parsed, records = rejoin(raw, ((None, r'(?<=PX1_FAIL stage=o)\[\s*1\.994795\] client \(73\) used greatest stack depth: 13536 bytes left\r?\n(?=ne-native-write errno=16)'),), run)
    assert re.findall(r'PX1_FAIL stage=(\S+) errno=(\d+)', parsed) == [('one-native-write', '16')]
    assert 'PX1_EXIT=1' in parsed and not re.findall(r'PX1_ROW|PX1_RESULT|PX1_CLIENT', parsed)
    assert not any(x in raw for x in ('WARNING:', 'Oops:', 'kernel BUG'))
    records.append(dict(run=str(run), record='guest-failure', failure_stage='one-native-write', client_errno=16,
                        failure_reason='private-completion-token-consumed-by-observer', guest_exit=1, error_count=1,
                        emitted_case_records=0))
    return records


def check_snapshot(r, stage, capacity, account, head, tail, buffers, changed=0, waiting=False):
    expected = (capacity, capacity, capacity, account, head, tail, len(buffers), sum(b[1] for b in buffers), changed)
    assert tuple(r[stage+'_'+k] for k in RING) == expected, (r['index'], stage, 'ring')
    wanted = (1, 1, 1, 1, 1, 0, 0) if waiting else (0, 0, 0, 0, -1, -1, 1)
    assert tuple(r[stage+'_'+k] for k in WAIT) == wanted, (r['index'], stage, 'wait')
    for i in range(3):
        wanted_buffer = buffers[i] if i < len(buffers) else (0,)*6
        keys = (stage+'_'+(k[:-9]+str(i)+'_retained' if k.endswith('_retained') else k+str(i)) for k in BUFFER)
        assert tuple(r[k] for k in keys) == wanted_buffer, (r['index'], stage, i)


def passed(run):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('48', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) grown_without_read=(\d+) retained_waits=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('48', '16', '32', '393408', 'pass')]
    specs = (
        (2, r'(?<=joined_observed_ns=219)\[\s*2\.655444\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r?\n(?=0116310 resize_r)'),
        (2, r'(?<=resize_r)\[\s*2\.657945\] clocksource: CPU0       8581360848 < CPU2       8581361354 \(cycles\)\r?\n(?=equested=4096 re)'),
        (2, r'(?<=equested=4096 re)\[\s*2\.660524\] tsc: Marking TSC unstable due to clocksource watchdog\r?\n(?=size_result=-1 resize_errno=16)'),
    )
    parsed, notices = rejoin(raw, specs, run)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 178, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        progress, path, size, hold, repeat = (r[k] for k in ('progress', 'path', 'tail_bytes', 'hold_ms', 'repeat'))
        assert progress in (0, 1) and path in (0, 1, 2) and size in (1, 7) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == progress*24+path*8+(1, 7).index(size)*4+(3, 20).index(hold)*2+repeat
        assert r['total_write'] == r['write_result'] == progress*8192+size
        assert r['write_calls'] == r['write_returns'] == 1 and r['worker_pid'] > 0 and r['errors'] == 0
        requested = (4096, 8192, 16384)[path]
        assert r['resize_requested'] == requested and r['resize_result'] == (requested if path else -1)
        assert r['resize_errno'] == (0 if path else errno.EBUSY)
        account = r['parked_user_accounted']
        assert account >= 2
        original = ((0, 4096, 16, 1, 1, 1), (0, 4096, 16, 1, 2, 1))
        check_snapshot(r, 'parked', 2, account, 2, 0, original, waiting=True)
        capacity, account = (4, account+2) if path == 2 else (2, account)
        grown = original+((0, size, 16, 1, 0, 1),)
        buffers = grown if path == 2 else original
        check_snapshot(r, 'resized', capacity, account, 3 if path == 2 else 2, 0, buffers,
                       changed=int(path != 0), waiting=path != 2)
        check_snapshot(r, 'held', capacity, account, 3 if path == 2 else 2, 0, buffers, waiting=path != 2)
        joined = grown if path == 2 else ((0, 4096, 16, 1, 2, 1), (0, size, 16, 1, 1, 1))
        check_snapshot(r, 'joined', capacity, account, 3, 0 if path == 2 else 1, joined)
        for name in ('write', 'resize', 'hold', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['hold_ns'] >= hold*1_000_000
        timeline = [r[k] for k in ('write_begin_ns', 'parked_observed_ns', 'resize_begin_ns', 'resize_end_ns',
                                   'resized_observed_ns', 'hold_begin_ns', 'hold_end_ns', 'held_observed_ns')]
        assert timeline == sorted(timeline) and timeline[0] > 0
        assert r['resize_begin_ns'] < r['write_end_ns'] <= r['joined_observed_ns'] < r['drain_begin_ns'] < r['drain_end_ns']
        assert r['held_observed_ns'] <= r['joined_observed_ns']
        switches = [r[s+'_nvcsw'] for s in ('parked', 'resized', 'held', 'joined')]
        assert switches == sorted(switches)
        if path == 2:
            assert r['write_end_ns'] <= r['resized_observed_ns']
            assert r['reader_release_bytes'] == r['release_begin_ns'] == r['release_end_ns'] == r['release_ns'] == 0
        else:
            assert r['held_observed_ns'] < r['release_begin_ns'] < r['release_end_ns'] <= r['joined_observed_ns']
            assert r['release_ns'] == r['release_end_ns']-r['release_begin_ns'] > 0
            assert r['write_end_ns'] > r['release_begin_ns'] and r['reader_release_bytes'] == 4096
        assert r['received_bytes'] == 8192+size and r['eof'] == 1 and r['history_errors'] == 0
        r['completed_without_read'] = int(path == 2)
        r['same_entry_until_release'] = int(path != 2)
        r['resize_nvcsw_delta'] = r['resized_nvcsw']-r['parked_nvcsw']
        r['resize_to_return_ns'] = r['write_end_ns']-r['resize_begin_ns']
        r['release_to_return_ns'] = r['write_end_ns']-r['release_begin_ns'] if path != 2 else 0
    totals = dict(cases=48, write_calls=sum(r['write_calls'] for r in rows), write_returns=sum(r['write_returns'] for r in rows),
                  completed_without_read=sum(r['completed_without_read'] for r in rows),
                  same_entry_until_release=sum(r['same_entry_until_release'] for r in rows),
                  ring_replacements=sum(r['resized_ring_changed'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof'] for r in rows),
                  history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=48, write_calls=48, write_returns=48, completed_without_read=16,
                         same_entry_until_release=32, ring_replacements=32, received_bytes=393408,
                         eof_pipes=48, history_errors=0)
    records = [dict(run=str(run), record='case', **r) for r in rows]+notices
    records += [dict(run=str(run), record='client-result', total_cases=48, total_completed_without_read=16,
                     total_same_entry_until_release=32, total_received_bytes=393408),
                dict(run=str(run), record='module-result', total_cases=48),
                dict(run=str(run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()})]
    print(totals)
    for path in range(3):
        subset = [r for r in rows if r['path'] == path]
        print('path', path, 'cases', len(subset), 'resize nvcsw deltas', sorted({r['resize_nvcsw_delta'] for r in subset}))
        for name in ('resize_ns', 'resize_to_return_ns', 'release_to_return_ns', 'write_ns', 'drain_ns'):
            print(name, min(r[name] for r in subset), median(r[name] for r in subset), max(r[name] for r in subset))
    return records


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--failed-run', type=Path)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    records = failed(a.failed_run) if a.failed_run else []
    records += passed(a.run)
    fields = list(dict.fromkeys(k for record in records for k in record))
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader(); writer.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
