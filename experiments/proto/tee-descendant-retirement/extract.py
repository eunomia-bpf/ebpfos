#!/usr/bin/env python3
"""Extract native tee descendants after predecessors are drained and closed."""
import argparse
import csv
import gzip
from pathlib import Path
import re

STAGES = ('start', 'first_tee', 'second_tee', 'bound', 'file_closed',
          'known_drained', 'known_closed', 'grace', 'held', 'done')
ATTRS = ('present', 'slots', 'len', 'offset', 'flags', 'refs', 'mapping', 'version')


def queue(r, stage, q, present, size, offset=0, flags=0, refs=0, mapping=0, version=0):
    wanted = (present, 1, size, offset, flags, refs, mapping, version) if size else (present, 0, 0, 0, 0, 0, 0, 0)
    assert tuple(r[f'{stage}_q{q}_{k}'] for k in ATTRS) == wanted, (r['index'], stage, q)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) active=(\d+) status=(\w+)', raw) == [('72', '888', '0', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) old_future_cases=(\d+) old_releases=(\d+) new_releases=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('72', '24', '24', '192', '295488', 'pass')]
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 396, (len(pairs), line)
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
        base = r['start_q0_refs']
        assert base >= 1+kind
        for q in range(3):
            flags = 16 if not kind and q == 0 else 0
            queue(r, 'start', q, 1, size if q == 0 else 0, offset, flags, base, kind, 1)
            queue(r, 'first_tee', q, 1, size if q < 2 else 0, offset, flags, base+1, kind, 1)
            queue(r, 'second_tee', q, 1, size, offset, flags, base+2, kind, 2 if method == 2 else 1)
            version = 1 if q == 2 and method == 0 else 2
            queue(r, 'bound', q, 1, size, offset, flags, base+2, kind, version)
            queue(r, 'file_closed', q, 1, size, offset, flags, 3, 0, version)
            for stage in ('known_drained', 'known_closed', 'grace', 'held'):
                present = int(q == 2 or stage == 'known_drained')
                queue(r, stage, q, present, size if q == 2 else 0, offset, flags, 1, 0, version)
            queue(r, 'done', q, int(q == 2), 0)
        reads = 1+int(size > 1)
        parents_gone = ('known_drained', 'known_closed', 'grace', 'held', 'done')
        for stage in STAGES:
            for version in ('old', 'new'):
                if stage == 'start':
                    gets = 0
                elif stage == 'first_tee':
                    gets = int(version == 'old')
                else:
                    gets = (1 if method == 2 else 2) if version == 'old' else int(method == 2)
                assert r[f'{stage}_{version}_gets'] == gets
                n = 0
                if stage in parents_gone and version == 'new':
                    n = 2
                if stage == 'done':
                    n = int(method == 0) if version == 'old' else (2 if method == 0 else 3)
                assert r[f'{stage}_{version}_confirms'] == n*reads
                assert r[f'{stage}_{version}_releases'] == n
                assert r[f'{stage}_{version}_steals'] == 0
                for hook in ('confirm', 'release'):
                    stamp = r[f'{stage}_{version}_{hook}_ns']
                    if n:
                        if stage == 'done' and (version == 'old' or method != 0):
                            assert r['leaf_drain_begin_ns'] <= stamp <= r['leaf_drain_end_ns']
                        else:
                            assert r['parent_drain_begin_ns'] <= stamp <= r['parent_drain_begin_ns']+r['parent_drain_ns']
                    else:
                        assert stamp == 0
        assert r['bind_count'] == (3 if method == 1 else 2)
        assert r['bind_call_ns'] >= r['bind_store_ns'] >= 0
        assert all(r[k] > 0 for k in ('first_tee_ns', 'second_tee_ns', 'parent_drain_ns', 'parent_close_ns', 'grace_ns', 'leaf_drain_ns'))
        assert r['grace_ns'] == r['grace_end_ns']-r['grace_begin_ns']
        assert r['leaf_drain_ns'] == r['leaf_drain_end_ns']-r['leaf_drain_begin_ns']
        timeline = [r['start_observed_ns'], r['first_tee_observed_ns'], r['second_tee_observed_ns'], r['bound_observed_ns'],
                    r['file_closed_observed_ns'], r['parent_drain_begin_ns'], r['parent_drain_begin_ns']+r['parent_drain_ns'],
                    r['known_drained_observed_ns'], r['known_closed_observed_ns'], r['grace_begin_ns'], r['grace_end_ns'],
                    r['grace_observed_ns'], r['held_observed_ns'], r['leaf_drain_begin_ns'], r['leaf_drain_end_ns'], r['done_observed_ns']]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['old_future'] == int(method == 0) and r['received_bytes'] == 3*size and r['eof_pipes'] == 3
        assert r['source_errors'] == r['history_errors'] == 0
        r['observed_hold_ns'] = r['held_observed_ns']-r['grace_observed_ns']
        r['old_confirm_after_grace_ns'] = r['done_old_confirm_ns']-r['grace_end_ns'] if method == 0 else 0
        r['old_release_after_grace_ns'] = r['done_old_release_ns']-r['grace_end_ns'] if method == 0 else 0
        r['descendant_refs_after_known_close'] = r['known_closed_q2_refs']
    totals = dict(cases=72, old_future_cases=sum(r['old_future'] for r in rows),
                  old_gets=sum(r['done_old_gets'] for r in rows), new_gets=sum(r['done_new_gets'] for r in rows),
                  old_confirms=sum(r['done_old_confirms'] for r in rows), new_confirms=sum(r['done_new_confirms'] for r in rows),
                  old_releases=sum(r['done_old_releases'] for r in rows), new_releases=sum(r['done_new_releases'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof_pipes'] for r in rows), calls=888)
    assert totals == dict(cases=72, old_future_cases=24, old_gets=120, new_gets=24, old_confirms=40, new_confirms=320,
                         old_releases=24, new_releases=192, received_bytes=295488, eof_pipes=216, calls=888)
    fields = ['run', 'record']+list(rows[0])+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(run=str(a.run), record='case', **r))
        w.writerow(dict(run=str(a.run), record='client-result', total_cases=72, total_old_future_cases=24,
                        total_old_releases=24, total_new_releases=192, total_received_bytes=295488))
        w.writerow(dict(run=str(a.run), record='module-result', total_cases=72, total_calls=888))
        w.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(totals)
    print('CSV', len(rows)+3, 'records', a.out.stat().st_size, 'bytes')
    for method in (0, 1, 2):
        subset = [r for r in rows if r['method'] == method]
        print('method', method, 'cases', len(subset))
        for name in ('bind_call_ns', 'bind_store_ns', 'first_tee_ns', 'second_tee_ns', 'parent_drain_ns', 'parent_close_ns', 'grace_ns', 'observed_hold_ns', 'leaf_drain_ns', 'old_release_after_grace_ns'):
            print(name, min(r[name] for r in subset), max(r[name] for r in subset))


if __name__ == '__main__':
    main()
