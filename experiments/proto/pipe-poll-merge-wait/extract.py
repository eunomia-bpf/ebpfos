#!/usr/bin/env python3
"""Read the complete native poll-wait record, retaining exact console splits."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import re
from statistics import median


def extract(run):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('24', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) polls=(\d+) fresh_attempts=(\d+) merged=(\d+) rejected=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('24', '24', '24', '16', '8', '131200', 'pass')]
    parsed, notices = raw, []
    specs = (
        (6, r'(?<=fresh_buffer1_refs=1 fresh_buff)\[    2\.630960\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r\n(?=er1_tag=66 held_)'),
        (6, r'(?<=er1_tag=66 held_)\[    2\.633399\] clocksource: CPU0      11335555697 < CPU2      11335555829 \(cycles\)\r\n(?=ring_size=2 held)'),
        (6, r'(?<=ring_size=2 held)\[    2\.635919\] tsc: Marking TSC unstable due to clocksource watchdog\r\n(?=_max_usage=2 held_head=2)'),
    )
    for index, pattern in specs:
        found = list(re.finditer(pattern, raw))
        assert len(found) == 1
        m = found[0]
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
        assert len(pairs) == 190
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        rows.append(r)
    assert len(rows) == 24 and [r['index'] for r in rows] == list(range(24))
    for r in rows:
        seed, request, hold, repeat = (r[k] for k in ('seed_request_bytes', 'fresh_request_bytes', 'hold_ms', 'repeat'))
        assert seed in (1, 7, 4096) and request in (1, 7) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == (1, 7, 4096).index(seed)*8+(1, 7).index(request)*4+(3, 20).index(hold)*2+repeat
        assert tuple(r[k] for k in ('files_distinct', 'pipe_shared', 'ops_equal', 'original_nonblock', 'fresh_nonblock')) == (1, 1, 1, 0, 1)
        appended = request if seed < 4096 else 0
        assert r['fresh_result'] == (request if appended else -1) and r['fresh_errno'] == (0 if appended else errno.EAGAIN)
        for stage in ('initial', 'parked', 'fresh', 'held', 'joined'):
            initial, joined = stage == 'initial', stage == 'joined'
            added = appended if stage in ('fresh', 'held', 'joined') else 0
            buffers = [(0, 4096, 16, 1, 35), (0, seed+added, 16, 1, 66)]
            if joined:
                buffers = buffers[1:]
            keys = ('ring_size', 'max_usage', 'head', 'tail', 'slots', 'bytes', 'poll_usage', 'waiters')
            expected = (2, 2, 2, int(joined), len(buffers), sum(b[1] for b in buffers), int(not initial), int(not initial and not joined))
            assert tuple(r[stage+'_'+k] for k in keys) == expected, (r['index'], stage, 'ring')
            keys = ('entry_retained', 'function_retained', 'private_retained', 'task_matches', 'file_matches', 'exclusive', 'key', 'triggered')
            expected = (0,)*8 if initial or joined else (1, 1, 1, 1, 1, 0, 284, 0)
            assert tuple(r[stage+'_'+k] for k in keys) == expected, (r['index'], stage, 'wait')
            if initial:
                assert (r['initial_state'], r['initial_on_cpu'], r['initial_nvcsw']) == (-1, -1, 0)
            elif not joined:
                assert (r[stage+'_state'], r[stage+'_on_cpu']) == (1, 0)
            for i in range(2):
                p = stage+f'_buffer{i}_'
                keys = ('offset', 'len', 'flags', 'refs', 'tag')
                assert tuple(r[p+k] for k in keys) == (buffers[i] if i < len(buffers) else (0,)*5), (r['index'], stage, i, 'buffer')
        timeline = [r[k] for k in ('initial_observed_ns', 'poll_begin_ns', 'parked_observed_ns',
                                  'fresh_write_begin_ns', 'fresh_write_end_ns', 'fresh_observed_ns',
                                  'hold_begin_ns', 'hold_end_ns', 'held_observed_ns', 'release_begin_ns',
                                  'release_end_ns', 'joined_ns', 'joined_observed_ns', 'drain_begin_ns', 'drain_end_ns')]
        assert timeline == sorted(timeline) and timeline[0] > 0
        assert r['release_begin_ns'] < r['poll_end_ns'] <= r['joined_ns']
        for name in ('poll', 'fresh_write', 'hold', 'release', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['hold_ns'] >= hold*1_000_000
        assert r['poll_tid'] > 0 and r['poll_calls'] == r['poll_returns'] == r['poll_result'] == 1
        assert r['poll_errno'] == r['done_after_fresh'] == r['done_after_hold'] == 0 and r['poll_mask'] == 260
        switches = [r[s+'_nvcsw'] for s in ('parked', 'fresh', 'held', 'joined')]
        assert switches == sorted(switches)
        assert r['original_flags'] == 1 and r['received_bytes'] == 4096+seed+appended and r['eof'] == 1 and r['history_errors'] == 0
        r['fresh_appended_bytes'] = appended
        r['merge_with_poll_still_sleeping'] = int(bool(appended))
        r['fresh_nvcsw_delta'] = r['fresh_nvcsw']-r['parked_nvcsw']
        r['held_nvcsw_delta'] = r['held_nvcsw']-r['parked_nvcsw']
        r['release_to_poll_return_ns'] = r['poll_end_ns']-r['release_begin_ns']
    totals = dict(cases=24, polls=sum(r['poll_calls'] for r in rows), fresh_attempts=24,
                  merged=sum(r['merge_with_poll_still_sleeping'] for r in rows), rejected=sum(r['fresh_errno'] == errno.EAGAIN for r in rows),
                  appended_bytes=sum(r['fresh_appended_bytes'] for r in rows), retained_waits=24,
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof'] for r in rows),
                  history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=24, polls=24, fresh_attempts=24, merged=16, rejected=8, appended_bytes=64,
                          retained_waits=24, received_bytes=131200, eof_pipes=24, history_errors=0)
    records = [dict(run=str(run), record='case', **r) for r in rows]+notices
    records += [dict(run=str(run), record='client-result', **{'total_'+k: v for k, v in totals.items()}),
                dict(run=str(run), record='module-result', total_cases=24),
                dict(run=str(run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()})]
    records.append(dict(run=str(run), record='post-join-observations',
                        joined_on_cpu_count=sum(r['joined_on_cpu'] == 1 for r in rows),
                        joined_dead_off_cpu_count=sum((r['joined_state'], r['joined_on_cpu']) == (128, 0) for r in rows),
                        joined_dead_on_cpu_count=sum((r['joined_state'], r['joined_on_cpu']) == (128, 1) for r in rows),
                        joined_running_on_cpu_count=sum((r['joined_state'], r['joined_on_cpu']) == (0, 1) for r in rows)))
    print(totals)
    for size in (1, 7, 4096):
        subset = [r for r in rows if r['seed_request_bytes'] == size]
        print('seed', size, 'cases', len(subset), 'fresh/held nvcsw deltas',
              sorted({r['fresh_nvcsw_delta'] for r in subset}), sorted({r['held_nvcsw_delta'] for r in subset}))
        for name in ('fresh_write_ns', 'poll_ns', 'hold_ns', 'release_ns', 'release_to_poll_return_ns', 'drain_ns'):
            values = [r[name] for r in subset]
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
