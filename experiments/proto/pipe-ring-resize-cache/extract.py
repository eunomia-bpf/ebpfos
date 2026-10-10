#!/usr/bin/env python3
"""Extract real ring replacement, preserved cache references and exact reads."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median

ATTRS = ('ring_size', 'max_usage', 'nr_accounted', 'head', 'tail', 'slots', 'bytes', 'ring_changed', 'ops_in_ring',
         'offset0', 'len0', 'flags0', 'refs0', 'id0', 'offset1', 'len1', 'flags1', 'refs1', 'id1',
         'cached', 'cache0_id', 'cache0_refs', 'cache1_id', 'cache1_refs')


def snapshot(r, stage, capacity, head, tail, sizes=(), changed=0, cache0=False, cache1=False):
    expected = (capacity, capacity, capacity, head, tail, len(sizes), sum(sizes), changed, len(sizes))
    for i in range(2):
        expected += (0, sizes[i], 16, 1, i+1) if i < len(sizes) else (0,)*5
    expected += (int(cache0)+int(cache1), int(cache0), int(cache0), 2 if cache1 else 0, int(cache1))
    assert tuple(r[f'{stage}_{k}'] for k in ATTRS) == expected, (r['index'], stage)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) graces=(\d+) ring_changes=(\d+) status=(\w+)', raw) == [('48', '336', '48', '60', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) resize_calls=(\d+) two_cached_one_slot=(\d+) cache_reuses=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('48', '60', '12', '48', '360576', 'pass')]
    # Rejoin only intact observed notices at these exact field boundaries.
    # Compressed raw is unchanged and every removed fragment has a CSV record.
    specifications = (
        (1, r'(?<=resize2_ring_size=2 res)\[\s*1\.949550\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input2\r?\n(?=ize2_max_usage=2)'),
        (1, r'(?<=resize2_nr_accounted=2 resize2_)\[\s*1\.953975\] input: AT Translated Set 2 keyboard as /devices/platform/i8042/serio0/input/input3\r?\n(?=head=0 resize2_tail=0)'),
        (12, r'(?<=grace_begi)\[\s*3\.079741\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=n_ns=2520310630 grace_end_ns=2620183970)'),
        (23, r'(?<=seed_cache1_id=0 seed)\[\s*4\.079590\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r?\n(?=_cache1_refs=0 empty_ring_size=2)'),
        (23, r'(?<=_cache1_refs=0 empty_ring_size=2)\[\s*4\.080507\] clocksource: CPU1      15880814522 < CPU0      15880815094 \(cycles\)\r?\n\[\s*4\.080507\] tsc: Marking TSC unstable due to clocksource watchdog\r?\n(?= empty_max_usage=2)'),
    )
    parsed, insertions = raw, []
    for index, pattern in specifications:
        matches = list(re.finditer(pattern, raw))
        assert len(matches) <= 1
        for match in matches:
            assert re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1] == str(index)
            parsed = parsed.replace(match.group(), '', 1)
            insertions.append((index, match.group()))
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 201, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        warm, path, rewrite, repeat = (r[k] for k in ('warm_pages', 'path', 'rewrite_bytes', 'repeat'))
        assert warm in (1, 2) and path in (0, 1, 2, 3) and rewrite in (1, 7, 4096) and repeat in (0, 1)
        assert r['index'] == (warm-1)*24+path*6+(1, 7, 4096).index(rewrite)*2+repeat
        requested1 = (8192, 4096, 16384, 4096)[path]
        requested2 = 16384 if path == 3 else 0
        assert r['resize1_requested'] == r['resize1_result'] == requested1
        assert r['resize2_requested'] == r['resize2_result'] == requested2
        assert r['resize_calls'] == 1+int(path == 3)
        first_capacity = requested1//4096
        final_capacity = 4 if path == 3 else first_capacity
        snapshot(r, 'seed', 2, warm, 0, (4096,)*warm)
        snapshot(r, 'empty', 2, warm, warm, cache0=True, cache1=warm == 2)
        snapshot(r, 'resize1', first_capacity, 0, 0, changed=1, cache0=True, cache1=warm == 2)
        snapshot(r, 'resize2', final_capacity, 0, 0, changed=int(path == 3), cache0=True, cache1=warm == 2)
        snapshot(r, 'grace', final_capacity, 0, 0, cache0=True, cache1=warm == 2)
        snapshot(r, 'rewritten', final_capacity, 1, 0, (rewrite,), cache1=warm == 2)
        snapshot(r, 'done', final_capacity, 1, 1, cache0=True, cache1=warm == 2)
        for name in ('resize1', 'grace', 'grace_call', 'rewrite', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['resize2_ns'] == r['resize2_end_ns']-r['resize2_begin_ns']
        if path == 3:
            assert r['resize2_ns'] > 0
        else:
            assert r['resize2_begin_ns'] == r['resize2_end_ns'] == r['resize2_ns'] == 0
        names = ['resize1_begin_ns', 'resize1_end_ns']
        if path == 3:
            names += ['resize2_begin_ns', 'resize2_end_ns']
        names += ['grace_call_begin_ns', 'grace_begin_ns', 'grace_end_ns', 'grace_call_end_ns',
                  'rewrite_begin_ns', 'rewrite_end_ns', 'drain_begin_ns', 'drain_end_ns']
        timeline = [r[k] for k in names]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['two_cached_one_slot'] == int(warm == 2 and first_capacity == 1)
        assert r['cache_reuse'] == r['eof'] == 1 and r['history_errors'] == 0
        assert r['received_bytes'] == warm*4096+rewrite
        r['actual_ring_replacements'] = r['resize1_ring_changed']+r['resize2_ring_changed']
        r['extra_cached_pages_at_first_resize'] = max(0, r['resize1_cached']-r['resize1_ring_size'])
    totals = dict(cases=len(rows), calls=336, graces=48, resize_calls=sum(r['resize_calls'] for r in rows),
                  ring_replacements=sum(r['actual_ring_replacements'] for r in rows),
                  two_cached_one_slot=sum(r['two_cached_one_slot'] for r in rows), cache_reuses=sum(r['cache_reuse'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof'] for r in rows),
                  history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=48, calls=336, graces=48, resize_calls=60, ring_replacements=60,
                         two_cached_one_slot=12, cache_reuses=48, received_bytes=360576, eof_pipes=48, history_errors=0)
    failures = []
    if (a.run/'publication-whitespace.log.gz').exists():
        log = gzip.decompress((a.run/'publication-whitespace.log.gz').read_bytes())
        first_csv = gzip.decompress((a.run/'first-whitespace.csv.gz').read_bytes())
        first_extract = gzip.decompress((a.run/'first-whitespace-extract.py.gz').read_bytes()).decode()
        assert b'trailing whitespace.' in log and b'(cycles)\r\n' in first_csv
        assert 'inserted_fragment=fragment.rstrip()' in first_extract
        failures.append(dict(run=str(a.run), record='host-publication-failure', failure_stage='git-diff-cached-check',
                             failure_reason='CRLF-inside-quoted-CSV-field', error_count=1, check_returncode=2))
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment_json', 'console_reassemblies',
              'failure_stage', 'failure_reason', 'error_count', 'check_returncode']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(run=str(a.run), record='case', **r))
        w.writerow(dict(run=str(a.run), record='client-result', total_cases=48, total_resize_calls=60, total_two_cached_one_slot=12,
                        total_cache_reuses=48, total_received_bytes=360576))
        w.writerow(dict(run=str(a.run), record='module-result', total_cases=48, total_calls=336, total_graces=48, total_ring_replacements=60))
        w.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in insertions:
            w.writerow(dict(run=str(a.run), record='console-reassembly', index=index, inserted_fragment_json=json.dumps(fragment), console_reassemblies=1))
        for failure in failures:
            w.writerow(failure)
    assert a.out.stat().st_size <= 1_000_000
    print(totals)
    print('CSV', len(rows)+3+len(insertions)+len(failures), 'records', a.out.stat().st_size, 'bytes')
    for path in range(4):
        subset = [r for r in rows if r['path'] == path]
        print('path', path, 'cases', len(subset))
        for name in ('resize1_ns', 'resize2_ns', 'grace_ns', 'rewrite_ns', 'drain_ns'):
            print(name, min(r[name] for r in subset), median(r[name] for r in subset), max(r[name] for r in subset))


if __name__ == '__main__':
    main()
