#!/usr/bin/env python3
"""Extract actual fresh merges, retained waits, histories and full timings."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import re
from statistics import median


def extract(run, original_label=False):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('24', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) old_writes=(\d+) fresh_attempts=(\d+) merged=(\d+) rejected=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('24', '72', '24', '16', '8', '295168', 'pass')]
    parsed, notices = raw, []
    specs = (
        (0, r'(?<=joined_nr_accou)\[    1\.272587\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=nted=4 joined_head=5)'),
        (6, r'(?<=worker0_result=1 work)\[    2\.420168\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=er0_begin_ns=2018093409)'),
        (2, r'(?<=parked_buffer2_len=0 parked_buffer)\[    1\.988931\] clocksource: Watchdog remote CPU 1 read timed out\r?\n(?=2_flags=0 parked_buffer2_refs=0)'),
        (23, r'(?<=held_buffer1_tag=35 held_buffer2_offset)\[    6\.726760\] PX1_RESULT cases=24 status=pass\r?\n(?==0 held_buffer2_len=4096)'),
    )
    for index, pattern in specs:
        found = list(re.finditer(pattern, raw))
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
        assert len(pairs) == 336, (len(pairs), line)
        if original_label:
            # The first occurrence is the input; the later one is the snapshot.
            assert pairs[3][0] == 'fresh_bytes' and sum(k == 'fresh_bytes' for k, _ in pairs) == 2
            pairs[3] = ('fresh_request_bytes', pairs[3][1])
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        rows.append(r)
    assert len(rows) == 24 and [r['index'] for r in rows] == list(range(24))
    for r in rows:
        size, fresh_size, hold, repeat = (r[k] for k in ('chunk_bytes', 'fresh_request_bytes', 'hold_ms', 'repeat'))
        assert r['writers'] == 3 and size in (1, 7, 4096) and fresh_size in (1, 7) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == (1, 7, 4096).index(size)*8+(1, 7).index(fresh_size)*4+(3, 20).index(hold)*2+repeat
        assert tuple(r[k] for k in ('files_distinct', 'pipe_shared', 'ops_equal', 'original_nonblock', 'fresh_nonblock')) == (1, 1, 1, 0, 1)
        assert r['original_flags_after_fresh'] == 1
        merged = size < 4096
        appended = fresh_size if merged else 0
        assert r['fresh_result'] == (fresh_size if merged else -1) and r['fresh_errno'] == (0 if merged else errno.EAGAIN)
        for stage in ('parked', 'grown', 'fresh', 'held', 'joined'):
            initial, final = stage == 'parked', stage == 'joined'
            changed_len = appended if stage in ('fresh', 'held', 'joined') else 0
            original = [(0, 4096, 16, 1, 1, 35), (0, 4096, 16, 1, 2, 35)]
            added = [(0, size, 16, 1, 0, 65), (0, size+changed_len, 16, 1, 0, 66)]
            buffers = original if initial else original+added
            if final:
                buffers = buffers[1:]+[(0, size, 16, 1, 1, 67)]
            capacity = 2 if initial else 4
            expected = (capacity, capacity, capacity, 2 if initial else 5 if final else 4,
                        1 if final else 0, len(buffers), sum(b[1] for b in buffers), int(stage == 'grown'))
            keys = ('ring_size', 'max_usage', 'nr_accounted', 'head', 'tail', 'slots', 'bytes', 'ring_changed')
            assert tuple(r[stage+'_'+k] for k in keys) == expected, (r['index'], stage, 'ring')
            waitmask, donemask = (7, 0) if initial else ((0, 7) if final else (4, 3))
            assert r[stage+'_waiter_mask'] == waitmask and r[stage+'_done_mask'] == donemask
            assert r[stage+'_waiters'] == waitmask.bit_count()
            for i in range(3):
                p = stage+f'_wait{i}_'
                keys = ('state', 'on_cpu', 'entry_retained', 'function_retained', 'exclusive', 'rank')
                expected_wait = (1, 0, 1, 1, 1, i+1 if initial else 1) if waitmask & (1 << i) else (-1, -1, 0, 0, 0, 0)
                assert tuple(r[p+k] for k in keys) == expected_wait, (r['index'], stage, i, 'wait')
            for i in range(4):
                p = stage+f'_buffer{i}_'
                keys = ('offset', 'len', 'flags', 'refs', 'original_id', 'tag')
                assert tuple(r[p+k] for k in keys) == (buffers[i] if i < len(buffers) else (0,)*6), (r['index'], stage, i, 'buffer')
        timeline = [r[k] for k in ('parked_observed_ns', 'resize_begin_ns', 'resize_end_ns', 'grown_observed_ns',
                                  'fresh_write_begin_ns', 'fresh_write_end_ns', 'fresh_observed_ns', 'hold_begin_ns',
                                  'hold_end_ns', 'held_observed_ns', 'release_begin_ns', 'release_end_ns',
                                  'joined_observed_ns', 'drain_begin_ns', 'drain_end_ns')]
        assert timeline == sorted(timeline) and timeline[0] > 0
        for name in ('resize', 'fresh_write', 'hold', 'release', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['hold_ns'] >= hold*1_000_000 and r['resize_result'] == 16384
        for i in range(3):
            p = f'worker{i}_'
            assert r[p+'pid'] > 0 and r[p+'calls'] == r[p+'returns'] == 1 and r[p+'result'] == size
            assert 0 < r[p+'begin_ns'] < r['parked_observed_ns']
            assert r['resize_begin_ns'] < r[p+'end_ns'] <= (r['grown_observed_ns'] if i < 2 else r['joined_observed_ns'])
            if i == 2:
                assert r[p+'end_ns'] > r['release_begin_ns']
            switches = [r[s+f'_wait{i}_nvcsw'] for s in ('parked', 'grown', 'fresh', 'held', 'joined')]
            assert switches == sorted(switches)
            r[p+'write_ns'] = r[p+'end_ns']-r[p+'begin_ns']
            r[p+'resize_to_return_ns'] = r[p+'end_ns']-r['resize_begin_ns']
            r[p+'release_to_return_ns'] = r[p+'end_ns']-r['release_begin_ns'] if i == 2 else 0
        assert r['received_bytes'] == 8192+3*size+appended and r['eof'] == 1 and r['history_errors'] == 0
        r['fresh_merged_before_older_return'] = int(merged)
        r['fresh_appended_bytes'] = appended
        r['old_wait_entry_retained_after_fresh'] = 1
        r['fresh_nvcsw_delta'] = r['fresh_wait2_nvcsw']-r['grown_wait2_nvcsw']
    totals = dict(cases=24, old_writes=sum(sum(r[f'worker{i}_calls'] for i in range(3)) for r in rows),
                  fresh_attempts=24, merged=sum(r['fresh_merged_before_older_return'] for r in rows), rejected=8,
                  fresh_appended_bytes=sum(r['fresh_appended_bytes'] for r in rows), retained_old_waits=24,
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof'] for r in rows),
                  history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=24, old_writes=72, fresh_attempts=24, merged=16, rejected=8, fresh_appended_bytes=64,
                          retained_old_waits=24, received_bytes=295168, eof_pipes=24, history_errors=0)
    records = [dict(run=str(run), record='case', original_input_label='fresh_bytes' if original_label else '', **r) for r in rows]+notices
    records += [dict(run=str(run), record='client-result', **{'total_'+k: v for k, v in totals.items()}),
                dict(run=str(run), record='module-result', total_cases=24),
                dict(run=str(run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()})]
    print(totals)
    for size in (1, 7, 4096):
        subset = [r for r in rows if r['chunk_bytes'] == size]
        print('chunk', size, 'cases', len(subset), 'nvcsw deltas', sorted({r['fresh_nvcsw_delta'] for r in subset}))
        for name in ('resize_ns', 'fresh_write_ns', 'worker0_resize_to_return_ns', 'worker1_resize_to_return_ns',
                     'worker2_release_to_return_ns', 'hold_ns', 'release_ns', 'drain_ns'):
            values = [r[name] for r in subset]
            print(name, min(values), median(values), max(values))
    return records


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--first-run', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    records = []
    if a.first_run:
        records += extract(a.first_run, original_label=True)
        failure = json.loads(gzip.decompress((a.first_run/'extraction-failure.json.gz').read_bytes()))
        assert failure['exit_code'] == 1 and failure['guest_exit'] == 0
        records.append(dict(run=str(a.first_run), record='host-extraction-failure', failure_stage='host-extract',
                            host_exit=1, guest_exit=0, error_count=1, failure_reason=failure['reason']))
    records += extract(a.run)
    doc_failure_path = a.run/'documentation-check-failure.json.gz'
    if doc_failure_path.exists():
        failure = json.loads(gzip.decompress(doc_failure_path.read_bytes()))
        assert failure['python_exit'] == 1 and failure['wrapper_exit'] == 0 and failure['guest_exit'] == 0
        records.append(dict(run=str(a.run), record='host-shared-document-check-failure',
                            failure_stage=failure['stage'], host_exit=1, wrapper_exit=0, guest_exit=0,
                            error_count=1, failure_reason=failure['reason'], missing_link_target=failure['target']))
    preflight_path = a.run/'publication-preflight-failure.json.gz'
    if preflight_path.exists():
        failure = json.loads(gzip.decompress(preflight_path.read_bytes()))
        assert failure['host_exit'] == 1 and failure['guest_exit'] == 0 and failure['before_staging']
        records.append(dict(run=str(a.run), record='host-publication-preflight-failure',
                            failure_stage=failure['stage'], host_exit=1, guest_exit=0, error_count=1,
                            failure_reason=failure['reason'], extra_directory_entry=failure['extra_entry']))
    fields = list(dict.fromkeys(k for r in records for k in r))
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader(); w.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', len(fields), 'fields', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
