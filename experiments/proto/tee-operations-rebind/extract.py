#!/usr/bin/env python3
"""Extract native per-buffer bindings and actual callback calls after RCU."""
import argparse
import csv
import gzip
from pathlib import Path
import re

STAGES = ('start', 'before', 'duplicated', 'bound', 'grace', 'held', 'first', 'done')
QUEUE = ('slots', 'len', 'offset', 'flags', 'refs', 'mapping', 'version')


def queue(r, stage, owner, size, offset, flags, refs, mapping, version):
    want = (1, size, offset, flags, refs, mapping, version) if size else (0,)*7
    assert tuple(r[f'{stage}_{owner}_{k}'] for k in QUEUE) == want, (r['index'], stage, owner)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) active=(\d+) status=(\w+)', raw) == [('72', '672', '0', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) old_future_cases=(\d+) old_releases=(\d+) new_releases=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('72', '24', '24', '120', '196992', 'pass')]
    # Rejoin only these exact intact insertions. The raw console stays unchanged.
    patterns = (
        (1, r'(?<=start_old_confir)\[\s*1\.411313\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=ms=0)'),
        (8, r'(?<=before_copy_ve)\[\s*2\.422396\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=rsion=0)'),
    )
    parsed, insertions = raw, []
    for expected_index, pattern in patterns:
        matches = list(re.finditer(pattern, raw))
        assert len(matches) <= 1
        for match in matches:
            index = int(re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1])
            assert index == expected_index
            insertions.append((index, match.group()))
            parsed = parsed.replace(match.group(), '', 1)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 240, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 72 and [r['index'] for r in rows] == list(range(72))
    for r in rows:
        kind, method, size, order, repeat = (r[k] for k in ('kind', 'method', 'bytes', 'order', 'repeat'))
        assert kind in (0, 1) and method in (0, 1, 2) and size in (1, 7, 4096) and order in (0, 1) and repeat in (0, 1)
        assert r['index'] == kind*36+method*12+(1, 7, 4096).index(size)*4+order*2+repeat
        offset = 17 if kind and size == 1 else 123 if kind and size == 7 else 0
        assert r['offset'] == offset
        flags, base = (0 if kind else 16), r['start_source_refs']
        assert base >= 1+kind
        queue(r, 'start', 'source', size, offset, flags, base, kind, 1)
        queue(r, 'before', 'source', size, offset, flags, base, kind, 2 if method == 2 else 1)
        for stage in ('start', 'before'):
            queue(r, stage, 'copy', 0, 0, 0, 0, 0, 0)
        for owner in ('source', 'copy'):
            queue(r, 'duplicated', owner, size, offset, flags if owner == 'source' else 0, base+1, kind, 2 if method == 2 else 1)
            version = 1 if owner == 'copy' and method == 0 else 2
            queue(r, 'bound', owner, size, offset, flags if owner == 'source' else 0, base+1, kind, version)
            for stage in ('grace', 'held'):
                queue(r, stage, owner, size, offset, flags if owner == 'source' else 0, 2, 0, version)
            empty = owner == ('copy' if order else 'source')
            queue(r, 'first', owner, 0 if empty else size, offset, flags if owner == 'source' else 0, 1, 0, version)
            queue(r, 'done', owner, 0, 0, 0, 0, 0, 0)
        reads = 1+int(size > 1)
        for stage in STAGES:
            late = stage in ('first', 'done')
            for old in (True, False):
                version = 'old' if old else 'new'
                get = int(method != 2) if old else int(method == 2)
                assert r[f'{stage}_{version}_gets'] == (0 if stage in ('start', 'before') else get)
                active = (method == 0) if old else True
                if stage == 'first':
                    active = (method == 0 and order == 1) if old else (method != 0 or order == 0)
                    n = int(active)
                elif stage == 'done':
                    n = int(method == 0) if old else (1 if method == 0 else 2)
                else:
                    n = 0
                assert r[f'{stage}_{version}_confirms'] == n*reads
                assert r[f'{stage}_{version}_releases'] == n
                assert r[f'{stage}_{version}_steals'] == 0
                for hook in ('confirm', 'release'):
                    timestamp = r[f'{stage}_{version}_{hook}_ns']
                    if late and n:
                        assert r['drain_begin_ns'] <= timestamp <= r[f'{stage}_observed_ns']
                    else:
                        assert timestamp == 0
        assert r['bind_count'] == (2 if method == 1 else 1)
        assert r['bind_call_ns'] >= r['bind_store_ns'] >= 0
        for name in ('duplicate', 'grace', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        timeline = [r['start_observed_ns'], r['before_observed_ns'], r['duplicate_begin_ns'], r['duplicate_end_ns'],
                    r['duplicated_observed_ns'], r['bound_observed_ns'], r['grace_begin_ns'], r['grace_end_ns'],
                    r['grace_observed_ns'], r['held_observed_ns'], r['drain_begin_ns'], r['first_observed_ns'],
                    r['drain_end_ns'], r['done_observed_ns']]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['old_future'] == int(method == 0)
        assert r['received_bytes'] == 2*size and r['eof_pipes'] == 2 and r['source_errors'] == r['history_errors'] == 0
        r['observed_hold_ns'] = r['held_observed_ns']-r['grace_observed_ns']
        r['old_confirm_after_grace_ns'] = r['done_old_confirm_ns']-r['grace_end_ns'] if method == 0 else 0
        r['old_release_after_grace_ns'] = r['done_old_release_ns']-r['grace_end_ns'] if method == 0 else 0
        r['added_reference'] = r['duplicated_source_refs']-r['start_source_refs']
    totals = dict(cases=len(rows), old_future_cases=sum(r['old_future'] for r in rows),
                  old_gets=sum(r['done_old_gets'] for r in rows), new_gets=sum(r['done_new_gets'] for r in rows),
                  old_confirms=sum(r['done_old_confirms'] for r in rows), new_confirms=sum(r['done_new_confirms'] for r in rows),
                  old_releases=sum(r['done_old_releases'] for r in rows), new_releases=sum(r['done_new_releases'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof_pipes'] for r in rows), calls=672)
    assert totals == dict(cases=72, old_future_cases=24, old_gets=48, new_gets=24, old_confirms=40, new_confirms=200,
                         old_releases=24, new_releases=120, received_bytes=196992, eof_pipes=144, calls=672)
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment', 'console_reassemblies']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(run=str(a.run), record='case', **r))
        w.writerow(dict(run=str(a.run), record='client-result', total_cases=72, total_old_future_cases=24,
                        total_old_releases=24, total_new_releases=120, total_received_bytes=196992))
        w.writerow(dict(run=str(a.run), record='module-result', total_cases=72, total_calls=672))
        w.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in insertions:
            w.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                            inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(totals)
    print('CSV', len(rows)+3+len(insertions), 'records', a.out.stat().st_size, 'bytes')
    for method in (0, 1, 2):
        subset = [r for r in rows if r['method'] == method]
        print('method', method, 'cases', len(subset))
        for name in ('bind_call_ns', 'bind_store_ns', 'duplicate_ns', 'grace_ns', 'observed_hold_ns', 'drain_ns', 'old_release_after_grace_ns'):
            print(name, min(r[name] for r in subset), max(r[name] for r in subset))


if __name__ == '__main__':
    main()
