#!/usr/bin/env python3
"""Retain all native observations and the two exact inserted serial messages."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median


def extract(run):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('24', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) writes=(\d+) completed_by_growth=(\d+) held_writers=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('24', '60', '48', '12', '278688', 'pass')]
    parsed, notices = raw, []
    specs = (
        (0, r'(?<=received_bytes=8)\[    1\.270460\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=194 eof=1)'),
        (7, r'(?<=joined_waiter_mask=0 joi)\[    2\.416466\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=ned_done_mask=3)'),
    )
    for index, pattern in specs:
        found = list(re.finditer(pattern, raw))
        # A fresh run need not contain either historic interruption.
        assert len(found) <= 1
        for m in found:
            assert re.findall(r'PX1_ROW index=(\d+)', raw[:m.start()])[-1] == str(index)
            parsed = parsed.replace(m.group(), '', 1)
            notices.append(dict(run=str(run), record='console-reassembly', index=index,
                                inserted_fragment_json=json.dumps(m.group()), console_reassemblies=1))
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 267, (len(pairs), line)
        row = {k: int(v) for k, v in pairs}
        assert len(row) == len(pairs), 'duplicate fields'
        rows.append(row)
    assert len(rows) == 24 and [r['index'] for r in rows] == list(range(24))
    for r in rows:
        n, size, hold, repeat = (r[k] for k in ('writers', 'chunk_bytes', 'hold_ms', 'repeat'))
        assert n in (2, 3) and size in (1, 7, 4096) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == (n-2)*12+(1, 7, 4096).index(size)*4+(3, 20).index(hold)*2+repeat
        for stage in ('parked', 'grown', 'held', 'joined'):
            initial = stage == 'parked'
            final = stage == 'joined'
            head, tail = (2, 0) if initial else ((n+2, 1) if final else (4, 0))
            cap = 2 if initial else 4
            original = [(0, 4096, 16, 1, 1, 35), (0, 4096, 16, 1, 2, 35)]
            added = [(0, size, 16, 1, 0, 65), (0, size, 16, 1, 0, 66)]
            buffers = original if initial else original+added
            if final:
                buffers = buffers[1:]+([(0, size, 16, 1, 1, 67)] if n == 3 else [])
            keys = ('ring_size', 'max_usage', 'nr_accounted', 'head', 'tail', 'slots', 'bytes', 'ring_changed')
            expected = (cap, cap, cap, head, tail, len(buffers), sum(b[1] for b in buffers), int(stage == 'grown'))
            assert tuple(r[stage+'_'+k] for k in keys) == expected, (r['index'], stage, 'ring')
            waitmask = (1 << n)-1 if initial else (0 if final or n == 2 else 4)
            donemask = 0 if initial else ((1 << n)-1 if final else 3)
            assert r[stage+'_waiter_mask'] == waitmask and r[stage+'_done_mask'] == donemask
            assert r[stage+'_waiters'] == waitmask.bit_count()
            for i in range(3):
                p = stage+f'_wait{i}_'
                waiting = bool(waitmask & (1 << i))
                keys = ('state', 'on_cpu', 'entry_retained', 'function_retained', 'exclusive', 'rank')
                expected = (1, 0, 1, 1, 1, i+1 if initial else 1) if waiting else (-1, -1, 0, 0, 0, 0)
                assert tuple(r[p+k] for k in keys) == expected, (r['index'], stage, i, 'wait')
            for i in range(4):
                p = stage+f'_buffer{i}_'
                keys = ('offset', 'len', 'flags', 'refs', 'original_id', 'tag')
                assert tuple(r[p+k] for k in keys) == (buffers[i] if i < len(buffers) else (0,)*6), (r['index'], stage, i, 'buffer')
        times = [r[k] for k in ('parked_observed_ns', 'resize_begin_ns', 'resize_end_ns', 'grown_observed_ns',
                               'hold_begin_ns', 'hold_end_ns', 'held_observed_ns', 'release_begin_ns',
                               'release_end_ns', 'joined_observed_ns', 'drain_begin_ns', 'drain_end_ns')]
        assert times == sorted(times) and times[0] > 0
        for name in ('resize', 'hold', 'release', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['hold_ns'] >= hold*1_000_000 and r['resize_result'] == 16384
        for i in range(3):
            p = f'worker{i}_'
            if i >= n:
                assert all(r[p+k] == 0 for k in ('pid', 'calls', 'returns', 'result', 'begin_ns', 'end_ns'))
                continue
            assert r[p+'pid'] > 0 and r[p+'calls'] == r[p+'returns'] == 1 and r[p+'result'] == size
            assert 0 < r[p+'begin_ns'] < r['parked_observed_ns']
            assert r['resize_begin_ns'] < r[p+'end_ns'] <= (r['grown_observed_ns'] if i < 2 else r['joined_observed_ns'])
            if i == 2:
                assert r[p+'end_ns'] > r['release_begin_ns']
            # Counts describe context switches, not a count of wake callbacks.
            switches = [r[s+f'_wait{i}_nvcsw'] for s in ('parked', 'grown', 'held', 'joined')]
            assert switches == sorted(switches)
            r[p+'write_ns'] = r[p+'end_ns']-r[p+'begin_ns']
            r[p+'resize_to_return_ns'] = r[p+'end_ns']-r['resize_begin_ns']
            r[p+'release_to_return_ns'] = r[p+'end_ns']-r['release_begin_ns'] if i == 2 else 0
        assert r['received_bytes'] == 8192+n*size and r['eof'] == 1 and r['history_errors'] == 0
        r['growth_completed_writes'] = 2
        r['held_original_wait_entries'] = n-2
        r['two_added_buffers_despite_small_bytes'] = int(size < 4096)
    totals = dict(cases=24, writes=sum(r['writers'] for r in rows), completed_by_growth=48,
                  held_writers=12, received_bytes=sum(r['received_bytes'] for r in rows),
                  eof_pipes=sum(r['eof'] for r in rows), history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=24, writes=60, completed_by_growth=48, held_writers=12, received_bytes=278688, eof_pipes=24, history_errors=0)
    records = [dict(run=str(run), record='case', **r) for r in rows]+notices
    records += [dict(run=str(run), record='client-result', **{'total_'+k: v for k, v in totals.items()}),
                dict(run=str(run), record='module-result', total_cases=24),
                dict(run=str(run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()})]
    print(totals)
    for n in (2, 3):
        subset = [r for r in rows if r['writers'] == n]
        print('writers', n, 'cases', len(subset))
        for name in ('resize_ns', 'worker0_resize_to_return_ns', 'worker1_resize_to_return_ns',
                     'worker2_release_to_return_ns', 'hold_ns', 'release_ns', 'drain_ns'):
            values = [r.get(name, 0) for r in subset]
            print(name, min(values), median(values), max(values))
    return records


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    records = extract(a.run)
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
