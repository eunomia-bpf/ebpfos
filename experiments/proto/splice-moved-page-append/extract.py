#!/usr/bin/env python3
"""Extract measured native moves, appends, shared ranges and complete reads."""
import argparse
import csv
import gzip
from pathlib import Path
import re
from statistics import median

ATTRS = ('present', 'slots', 'bytes', 'offset0', 'len0', 'flags0', 'refs0', 'match0',
         'offset1', 'len1', 'flags1', 'refs1', 'match1', 'same_page')


def queue(r, stage, q, present, size=0, flags=0, refs=0, tail=0):
    expected = (present, int(bool(size))+int(bool(tail)), size+tail, 0, size, flags,
                refs, int(bool(size)), 0, tail, 16 if tail else 0, int(bool(tail)), 0, 0)
    assert tuple(r[f'{stage}_q{q}_{k}'] for k in ATTRS) == expected, (r['index'], stage, q)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--failed-run', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) status=(\w+)', raw) == [('48', '864', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) merged=(\d+) shared_merges=(\d+) destination_bytes=(\d+) alias_bytes=(\d+) status=(\w+)', raw) == [('48', '16', '8', '65856', '32832', 'pass')]
    # Rejoin only these exact observed interruptions, leaving compressed raw intact.
    specifications = (
        (1, r'(?<=seed_q2_fla)\[\s*1\.274652\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=gs0=0 seed_q2_refs0=0)'),
        (9, r'(?<=transferr)\[\s*2\.422838\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=ed_q1_match0=1 transferred_q1_offset1=0)'),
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
        assert len(pairs) == 272, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        method, size, tail, alias, repeat = (r[k] for k in ('method', 'seed_bytes', 'tail_bytes', 'alias', 'repeat'))
        assert method in (0, 1) and size in (1, 7, 4096) and tail in (1, 7) and alias in (0, 1) and repeat in (0, 1)
        assert r['index'] == method*24+(1, 7, 4096).index(size)*8+(1, 7).index(tail)*4+alias*2+repeat
        merges = int(not method and size+tail <= 4096)
        queue(r, 'seed', 0, 1, size, 16, 1)
        queue(r, 'seed', 1, 1)
        queue(r, 'seed', 2, 1)
        queue(r, 'shared', 0, 1, size, 16, 1+alias)
        queue(r, 'shared', 1, 1)
        queue(r, 'shared', 2, 1, size if alias else 0, 0, 2 if alias else 0)
        queue(r, 'transferred', 0, 1, size if method else 0, 16 if method else 0, 1+method+alias if method else 0)
        queue(r, 'transferred', 1, 1, size, 0 if method else 16, 1+method+alias)
        queue(r, 'transferred', 2, 1, size if alias else 0, 0, 1+method+alias if alias else 0)
        queue(r, 'closed', 0, 0)
        queue(r, 'closed', 1, 1, size, 0 if method else 16, 1+alias)
        queue(r, 'closed', 2, 1, size if alias else 0, 0, 2 if alias else 0)
        queue(r, 'appended', 0, 0)
        queue(r, 'appended', 1, 1, size+tail if merges else size, 0 if method else 16, 1+alias, 0 if merges else tail)
        queue(r, 'appended', 2, 1, size if alias else 0, 0, 2 if alias else 0)
        queue(r, 'done', 0, 0)
        queue(r, 'done', 1, 1)
        queue(r, 'done', 2, 1)
        for name in ('transfer', 'append', 'drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        timeline = [r[k] for k in ('transfer_begin_ns', 'transfer_end_ns', 'append_begin_ns', 'append_end_ns', 'drain_begin_ns', 'drain_end_ns')]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['merged'] == merges and r['destination_bytes'] == size+tail and r['alias_bytes'] == size*alias
        assert r['history_errors'] == 0 and r['eof_pipes'] == 2
        r['shared_merge'] = merges*alias
        r['added_original_refs'] = r['transferred_q1_refs0']-r['shared_q0_refs0']
        r['separate_tail_page'] = int(not merges)
    totals = dict(cases=len(rows), calls=864, merged=sum(r['merged'] for r in rows),
                  shared_merges=sum(r['shared_merge'] for r in rows), separate_tail_pages=sum(r['separate_tail_page'] for r in rows),
                  destination_bytes=sum(r['destination_bytes'] for r in rows), alias_bytes=sum(r['alias_bytes'] for r in rows),
                  eof_pipes=sum(r['eof_pipes'] for r in rows), history_errors=sum(r['history_errors'] for r in rows))
    assert totals == dict(cases=48, calls=864, merged=16, shared_merges=8, separate_tail_pages=32,
                         destination_bytes=65856, alias_bytes=32832, eof_pipes=96, history_errors=0)
    failures = []
    if a.failed_run:
        log = gzip.decompress((a.failed_run/'build.log.gz').read_bytes()).decode()
        source = gzip.decompress((a.failed_run/'probe-first-failure.c.gz').read_bytes()).decode()
        assert "implicit declaration of function ‘page_ref_count’ [-Werror=implicit-function-declaration]" in log
        assert 'probe.c:54:13: error:' in log and '#include <linux/page_ref.h>' not in source
        assert not (a.failed_run/'console.log.gz').exists()
        failures.append(dict(run=str(a.failed_run), record='host-build-failure', failure_stage='native-C-module',
                             failure_flag='-Werror=implicit-function-declaration', error_count=1, build_returncode=2, kvm_executed=0))
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment', 'console_reassemblies', 'failure_stage', 'failure_flag',
              'error_count', 'build_returncode', 'kvm_executed']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(run=str(a.run), record='case', **r))
        w.writerow(dict(run=str(a.run), record='client-result', total_cases=48, total_merged=16, total_shared_merges=8,
                        total_destination_bytes=65856, total_alias_bytes=32832))
        w.writerow(dict(run=str(a.run), record='module-result', total_cases=48, total_calls=864))
        w.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for failure in failures:
            w.writerow(failure)
        for index, fragment in insertions:
            w.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                            inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(totals)
    print('CSV', len(rows)+3+len(failures)+len(insertions), 'records', a.out.stat().st_size, 'bytes')
    for method in (0, 1):
        for alias in (0, 1):
            for small in (1, 0):
                subset = [r for r in rows if r['method'] == method and r['alias'] == alias and int(r['seed_bytes'] < 4096) == small]
                print('method', method, 'alias', alias, 'small', small, 'cases', len(subset))
                for name in ('transfer_ns', 'append_ns', 'drain_ns'):
                    print(name, min(r[name] for r in subset), median(r[name] for r in subset), max(r[name] for r in subset))


if __name__ == '__main__':
    main()
