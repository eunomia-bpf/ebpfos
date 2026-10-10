#!/usr/bin/env python3
"""Extract native failed/successful shrink observations and exact read verdicts."""
import argparse
import csv
import errno
import gzip
import json
from pathlib import Path
import re
from statistics import median

ATTRS = ('ring_size', 'max_usage', 'nr_accounted', 'user_accounted', 'head', 'tail', 'slots', 'bytes',
         'ring_changed', 'ops_in_ring', 'offset0', 'len0', 'flags0', 'refs0', 'id0', 'ops0_retained',
         'offset1', 'len1', 'flags1', 'refs1', 'id1', 'ops1_retained',
         'cached', 'cache0_id', 'cache0_refs', 'cache1_id', 'cache1_refs')
STAGES = ('seed', 'ready', 'queued', 'resized', 'grace', 'drained', 'reused', 'done')


def snapshot(r, stage, capacity, accounted, head, tail, buffers=(), changed=0, cache0=False, cache1=False):
    # Each buffer tuple: offset, length, flags, measured reference count, page ID, stored-method equality.
    expected = (capacity, capacity, capacity, accounted, head, tail, len(buffers),
                sum(b[1] for b in buffers), changed, len(buffers))
    for i in range(2):
        expected += buffers[i] if i < len(buffers) else (0,)*6
    expected += (int(cache0)+int(cache1), int(cache0), int(cache0), 2 if cache1 else 0, int(cache1))
    assert tuple(r[f'{stage}_{k}'] for k in ATTRS) == expected, (r['index'], stage)


def extract(run):
    raw = gzip.decompress((run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) graces=(\d+) ring_changes=(\d+) status=(\w+)', raw) == [('48', '384', '48', '24', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) rejected=(\d+) successful=(\d+) tiny_rejected=(\d+) cache_reuses=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('48', '24', '24', '8', '48', '426672', 'pass')]
    # This exact observed notice split row 0 of the first run, with no lost digits.
    pattern = r'(?<=grace_ta)\[\s*1\.441640\] clocksource: Watchdog remote CPU 1 read timed out\r?\n(?=il=4 grace_slots=2)'
    notices = list(re.finditer(pattern, raw))
    assert len(notices) <= 1
    parsed, extra = raw, []
    for match in notices:
        assert re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1] == '0'
        parsed = parsed.replace(match.group(), '', 1)
        extra.append(dict(run=str(run), record='console-reassembly', index=0,
                          inserted_fragment_json=json.dumps(match.group()), console_reassemblies=1))
    legacy = (run/'first-duplicate-check.log.gz').exists()
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        if legacy:
            # Rename only the first literal input label; all recorded values stay unchanged.
            line, n = re.subn(r'^(PX1_ROW index=\d+ warm_pages=[12] wrapped=[01]) seed_bytes=(1|7|4096)(?= path=)',
                              r'\1 queued_chunk_bytes=\2', line)
            assert n == 1
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 248, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs), 'duplicate fields'
        r['input_name_repaired'] = int(legacy)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        warm, wrapped, size, path, repeat = (r[k] for k in ('warm_pages', 'wrapped', 'queued_chunk_bytes', 'path', 'repeat'))
        assert warm in (1, 2) and wrapped in (0, 1) and size in (1, 7, 4096) and path in (0, 1) and repeat in (0, 1)
        assert r['index'] == (warm-1)*24+wrapped*12+(1, 7, 4096).index(size)*4+path*2+repeat
        target = 3 if wrapped else 4
        assert r['position_cycles'] == target-warm
        assert r['resize_requested'] == (8192 if path else 4096)
        assert r['resize_result'] == (8192 if path else -1) and r['resize_errno'] == (0 if path else errno.EBUSY)
        account = r['seed_user_accounted']
        assert account >= 4
        cache = dict(cache0=True, cache1=warm == 2)
        snapshot(r, 'seed', 4, account, warm, 0, ((0, 4096, 16, 1, 1, 0),)*1 + ((0, 4096, 16, 1, 2, 0),)*(warm-1))
        snapshot(r, 'ready', 4, account, target, target, **cache)
        refs0, refs1 = r['queued_refs0'], r['queued_refs1']
        assert refs0 >= 1 and refs1 >= 1
        buffers = ((0, size, 0, refs0, 3, 1), (0, size, 0, refs1, 4, 1))
        snapshot(r, 'queued', 4, account, target+2, target, buffers, **cache)
        capacity, final_account, head, tail = (2, account-2, 2, 0) if path else (4, account, target+2, target)
        snapshot(r, 'resized', capacity, final_account, head, tail, buffers, changed=path, **cache)
        snapshot(r, 'grace', capacity, final_account, head, tail, buffers, **cache)
        snapshot(r, 'drained', capacity, final_account, head, head, **cache)
        snapshot(r, 'reused', capacity, final_account, head+1, head, ((0, 7, 16, 1, 1, 0),), cache1=warm == 2)
        snapshot(r, 'done', capacity, final_account, head+1, head+1, **cache)
        for name in ('resize', 'grace', 'grace_call', 'read', 'rewrite', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        names = ['resize_begin_ns', 'resize_end_ns', 'grace_call_begin_ns', 'grace_begin_ns', 'grace_end_ns',
                 'grace_call_end_ns', 'read_begin_ns', 'read_end_ns', 'rewrite_begin_ns', 'rewrite_end_ns', 'drain_begin_ns', 'drain_end_ns']
        timeline = [r[k] for k in names]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['received_bytes'] == warm*4096+target-warm+2*size+7
        assert r['history_errors'] == 0 and r['eof'] == r['cache_reuse'] == 1
        r['accounting_delta'] = r['resized_user_accounted']-r['queued_user_accounted']
        r['ring_replacements'] = sum(r[s+'_ring_changed'] for s in STAGES)
        r['queued_bytes_fit_rejected_capacity'] = int(not path and 2*size <= r['resize_requested'])
    totals = dict(cases=48, rejected=sum(not r['path'] for r in rows), successful=sum(r['path'] for r in rows),
                  wrapped_rejected=sum(not r['path'] and r['wrapped'] for r in rows),
                  tiny_rejected=sum(not r['path'] and r['queued_chunk_bytes'] == 1 for r in rows),
                  byte_fit_rejected=sum(r['queued_bytes_fit_rejected_capacity'] for r in rows),
                  ring_replacements=sum(r['ring_replacements'] for r in rows), calls=384, graces=48,
                  cache_reuses=sum(r['cache_reuse'] for r in rows), received_bytes=sum(r['received_bytes'] for r in rows),
                  eof_pipes=sum(r['eof'] for r in rows), history_errors=sum(r['history_errors'] for r in rows),
                  input_names_repaired=sum(r['input_name_repaired'] for r in rows))
    assert totals == dict(cases=48, rejected=24, successful=24, wrapped_rejected=12, tiny_rejected=8, byte_fit_rejected=16,
                         ring_replacements=24, calls=384, graces=48, cache_reuses=48, received_bytes=426672,
                         eof_pipes=48, history_errors=0, input_names_repaired=48 if legacy else 0)
    extra += [dict(run=str(run), record='client-result', total_cases=48, total_rejected=24, total_successful=24,
                   total_tiny_rejected=8, total_cache_reuses=48, total_received_bytes=426672),
              dict(run=str(run), record='module-result', total_cases=48, total_calls=384, total_graces=48, total_ring_replacements=24),
              dict(run=str(run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()})]
    if legacy:
        log = gzip.decompress((run/'first-duplicate-check.log.gz').read_bytes()).decode()
        assert "duplicate field names: ['seed_bytes']" in log and 'ValueError: ambiguous CSV keys' in log
        extra.append(dict(run=str(run), record='host-extraction-failure', index=0, failure_stage='duplicate-field-check',
                          failure_reason='input-seed_bytes-collides-with-seed-snapshot-bytes', error_count=1, check_returncode=1))
    print(run, totals)
    for path in range(2):
        subset = [r for r in rows if r['path'] == path]
        print('path', path, 'cases', len(subset))
        for name in ('resize_ns', 'grace_ns', 'read_ns', 'rewrite_ns', 'drain_ns'):
            print(name, min(r[name] for r in subset), median(r[name] for r in subset), max(r[name] for r in subset))
    return [dict(run=str(run), record='case', **r) for r in rows]+extra


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--runs', type=Path, nargs='+', required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    records = []
    for run in args.runs:
        records += extract(run)
    fields = list(dict.fromkeys(k for record in records for k in record))
    with args.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    assert args.out.stat().st_size <= 1_000_000
    print('CSV', len(records), 'records', args.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
