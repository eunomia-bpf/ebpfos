#!/usr/bin/env python3
"""Extract actual empty-pipe ownership and page reuse across native RCU."""
import argparse
import csv
import gzip
from pathlib import Path
import re
from statistics import median

ATTRS = ('slots', 'bytes', 'offset', 'len', 'flags', 'refs', 'original', 'ops',
         'cached', 'cache0_original', 'cache0_refs', 'cache1_original', 'cache1_refs')


def queue(r, stage, q, size=0, flags=0, refs=0, original=1, offset=0, cache=None):
    buf = (1, size, offset, size, flags, refs, original, 1) if size else (0,)*8
    cached = (1, cache, 1, 0, 0) if cache is not None else (0,)*5
    assert tuple(r[f'{stage}_q{q}_{k}'] for k in ATTRS) == buf+cached, (r['index'], stage, q)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) graces=(\d+) status=(\w+)', raw) == [('72', '1296', '72', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) original_reuses=(\d+) alias_reuses=(\d+) empty_cache_cases=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('72', '36', '36', '54', '369360', 'pass')]
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 266, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 72 and [r['index'] for r in rows] == list(range(72))
    for r in rows:
        order, size, rewrite, repeat = (r[k] for k in ('order', 'seed_bytes', 'rewrite_bytes', 'repeat'))
        assert order in (0, 1, 2, 3) and size in (1, 7, 4096) and rewrite in (1, 7, 4096) and repeat in (0, 1)
        assert r['index'] == order*18+(1, 7, 4096).index(size)*6+(1, 7, 4096).index(rewrite)*2+repeat
        original_reuse, alias_reuse = int(order in (0, 2)), int(order in (1, 3))
        queue(r, 'seed', 0, size, 16, 1)
        queue(r, 'seed', 1)
        queue(r, 'shared', 0, size, 16, 1+int(bool(order)))
        queue(r, 'shared', 1, size if order else 0, 0, 2 if order else 0)
        if order == 2:
            queue(r, 'prefix', 0, size, 16, 2 if size > 1 else 1)
            queue(r, 'prefix', 1, size-1, 0, 2, offset=1)
        else:
            queue(r, 'prefix', 0, size-1, 16, 1+int(bool(order)), offset=1, cache=1 if size == 1 and not order else None)
            queue(r, 'prefix', 1, size if order else 0, 0, 2 if size > 1 else 1)
        for stage in ('drained', 'grace'):
            queue(r, stage, 0, cache=1 if original_reuse else None)
            queue(r, stage, 1, size if order == 1 else 0, 0, 1, cache=1 if order == 3 else None)
        queue(r, 'rewritten', 0, rewrite, 16, 1, original_reuse)
        queue(r, 'rewritten', 1, size if order == 1 else 0, 0, 1, cache=1 if order == 3 else None)
        queue(r, 'alias_drained', 0, rewrite, 16, 1, original_reuse)
        queue(r, 'alias_drained', 1, cache=1 if alias_reuse else None)
        queue(r, 'both_written', 0, rewrite, 16, 1, original_reuse)
        queue(r, 'both_written', 1, rewrite, 16, 1, alias_reuse)
        queue(r, 'done', 0, cache=original_reuse)
        queue(r, 'done', 1, cache=alias_reuse)
        for name in ('prefix', 'consume', 'grace', 'grace_call', 'original_write', 'alias_write', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        timeline = [r[k] for k in ('prefix_begin_ns', 'prefix_end_ns', 'consume_begin_ns', 'consume_end_ns',
                    'grace_call_begin_ns', 'grace_begin_ns', 'grace_end_ns', 'grace_call_end_ns',
                    'original_write_begin_ns', 'original_write_end_ns', 'alias_write_begin_ns', 'alias_write_end_ns',
                    'drain_begin_ns', 'drain_end_ns')]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['original_reuse'] == original_reuse and r['alias_reuse'] == alias_reuse
        assert r['empty_cache_case'] == int(order != 1)
        assert r['received_bytes'] == size*(2 if order else 1)+2*rewrite
        assert r['history_errors'] == 0 and r['eof_pipes'] == 2
        r['cached_pages_after_grace'] = r['grace_q0_cached']+r['grace_q1_cached']
        r['cached_original_after_grace'] = r['grace_q0_cache0_original']+r['grace_q1_cache0_original']
        r['queued_original_after_grace'] = r['grace_q0_original']+r['grace_q1_original']
    totals = dict(cases=len(rows), calls=1296, graces=72, original_reuses=sum(r['original_reuse'] for r in rows),
                  alias_reuses=sum(r['alias_reuse'] for r in rows), empty_cache_cases=sum(r['empty_cache_case'] for r in rows),
                  cached_originals_after_grace=sum(r['cached_original_after_grace'] for r in rows),
                  queued_originals_after_grace=sum(r['queued_original_after_grace'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof_pipes'] for r in rows),
                  history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=72, calls=1296, graces=72, original_reuses=36, alias_reuses=36, empty_cache_cases=54,
                         cached_originals_after_grace=54, queued_originals_after_grace=18,
                         received_bytes=369360, eof_pipes=144, history_errors=0)
    fields = ['run', 'record']+list(rows[0])+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(run=str(a.run), record='case', **r))
        w.writerow(dict(run=str(a.run), record='client-result', total_cases=72, total_original_reuses=36,
                        total_alias_reuses=36, total_empty_cache_cases=54, total_received_bytes=369360))
        w.writerow(dict(run=str(a.run), record='module-result', total_cases=72, total_calls=1296, total_graces=72))
        w.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(totals)
    print('CSV', len(rows)+3, 'records', a.out.stat().st_size, 'bytes')
    for order in range(4):
        subset = [r for r in rows if r['order'] == order]
        print('order', order, 'cases', len(subset))
        for name in ('prefix_ns', 'consume_ns', 'grace_ns', 'original_write_ns', 'alias_write_ns', 'drain_ns'):
            print(name, min(r[name] for r in subset), median(r[name] for r in subset), max(r[name] for r in subset))


if __name__ == '__main__':
    main()
