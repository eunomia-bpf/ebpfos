#!/usr/bin/env python3
"""Extract tee ownership, queued methods, completed RCU waits and byte histories."""
import argparse
import csv
import gzip
from pathlib import Path
import re


ATTRS = ('slots', 'bytes', 'offset', 'len', 'flags', 'refs', 'mapping',
         'confirm', 'release', 'page_match', 'ops_match')
PREFIXES = ('before', 'origin_after', 'copied', 'first_close', 'retired', 'grace', 'held', 'remaining')


def check_snapshot(r, prefix, size, offset, flags, refs, mapping, confirm, page, ops):
    expected = (1, size, offset, size, flags, refs, mapping, confirm, 1, page, ops) if size else (0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -1)
    assert tuple(r[prefix+'_'+k] for k in ATTRS) == expected, (r['index'], prefix)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) snapshots=(\d+) status=(\w+)', raw) == [('96', '864', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) duplicate_pages=(\d+) mutation_reads=(\d+) confirm_after_grace=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('96', '48', '24', '24', '131328', 'pass')]
    # Four intact insertions, including one inside a timestamp. Keep raw unchanged.
    patterns = (
        (16, r'(?<=origin_after_)\[\s*3\.114929\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=flags=16)'),
        (28, r'(?<=remaining_obse)\[\s*4\.114922\] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r?\n(?=rved_ns=36863498)'),
        (28, r'(?<=rved_ns=36863498)\[\s*4\.115760\] clocksource: CPU1      13231897837 < CPU0      13231900389 \(cycles\)\r?\n(?=70 first_read=1)'),
        (28, r'(?<=70 first_read=1 )\[\s*4\.115760\] tsc: Marking TSC unstable due to clocksource watchdog\r?\n(?=first_byte=35)'),
    )
    parsed = raw
    inserted = []
    for expected_index, pattern in patterns:
        matches = list(re.finditer(pattern, raw))
        assert len(matches) <= 1
        for match in matches:
            index = int(re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1])
            assert index == expected_index
            inserted.append((index, match.group()))
            parsed = parsed.replace(match.group(), '', 1)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 129, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 96 and [r['index'] for r in rows] == list(range(96))
    for r in rows:
        kind, method, size, order, hold, repeat = (r[k] for k in ('kind', 'method', 'bytes', 'order', 'hold_ms', 'repeat'))
        assert kind in (0, 1) and method in (0, 1) and size in (1, 7, 4096) and order in (0, 1) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == kind*48+method*24+(1, 7, 4096).index(size)*8+order*4+(hold == 20)*2+repeat
        offset = 17 if kind and size == 1 else 123 if kind and size == 7 else 0
        assert r['source_offset'] == offset and r['seeded'] == r['duplicated'] == size
        old_flags, base_refs = (0 if kind else 16), r['before_refs']
        assert base_refs >= 1+kind
        check_snapshot(r, 'before', size, offset, old_flags, base_refs, kind, kind, 1, 1)
        check_snapshot(r, 'origin_after', size, offset, old_flags, base_refs+(not method), kind, kind, 1, 1)
        dst_offset, dst_flags = (0 if method else offset), (16 if method else 0)
        page, ops, confirm = int(not method), int(not method or not kind), int(kind and not method)
        check_snapshot(r, 'copied', size, dst_offset, dst_flags, 1 if method else base_refs+1, confirm, confirm, page, ops)
        first_refs = 1 if method else (base_refs if not order else 2)
        first_mapping = int(kind and not method and not order)
        check_snapshot(r, 'first_close', size, dst_offset, dst_flags, first_refs, first_mapping, confirm, page, ops)
        for prefix in ('retired', 'grace', 'held'):
            check_snapshot(r, prefix, size, dst_offset, dst_flags, 1, 0, confirm, page, ops)
        check_snapshot(r, 'remaining', size-1, dst_offset+1, dst_flags, 1, 0, confirm, page, ops)
        assert r['first_read'] == r['eof'] == 1 and r['first_byte'] == (64 if kind and not method else 35)
        assert r['drained_bytes'] == size-1 and r['drain_reads'] == int(size > 1)
        assert r['history_errors'] == r['source_errors'] == r['empty_slots'] == 0
        timeline = [r['before_observed_ns'], r['duplicate_begin_ns'], r['duplicate_end_ns'],
                    r['origin_after_observed_ns'], r['copied_observed_ns'],
                    r['first_close_observed_ns'], r['retired_observed_ns'], r['grace_begin_ns'],
                    r['grace_end_ns'], r['grace_observed_ns'], r['held_observed_ns'],
                    r['read_begin_ns'], r['read_end_ns'], r['remaining_observed_ns']]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        if not order:
            assert r['copied_observed_ns'] <= r['origin_begin_ns'] <= r['origin_end_ns'] <= r['first_close_observed_ns'] <= r['file_begin_ns'] <= r['file_end_ns'] <= r['retired_observed_ns']
        else:
            assert r['copied_observed_ns'] <= r['file_begin_ns'] <= r['file_end_ns'] <= r['first_close_observed_ns'] <= r['origin_begin_ns'] <= r['origin_end_ns'] <= r['retired_observed_ns']
        for name in ('duplicate', 'origin', 'file', 'grace', 'read'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns']
        assert r['grace_ns'] > 0
        r['added_reference'] = r['origin_after_refs']-r['before_refs']
        r['non_pipe_refs_before'] = r['before_refs']-1
        r['source_close_page_drop'] = 0 if method else (r['copied_refs']-r['first_close_refs'] if order else r['first_close_refs']-r['retired_refs'])
        r['surviving_original_page'] = r['held_page_match']
        r['stored_file_ops_after_grace'] = int(r['grace_ops_match'] and r['grace_confirm'])
        r['visible_mutation'] = int(r['first_byte'] == 64)
        r['observed_hold_ns'] = r['held_observed_ns']-r['grace_observed_ns']
        r['after_close_ns'] = r['held_observed_ns']-r['retired_observed_ns']
        r['received_bytes'] = r['first_read']+r['drained_bytes']
        r['unreturned_first'] = r['held_bytes']-r['remaining_bytes']-r['first_read']
        assert r['unreturned_first'] == 0 and r['received_bytes'] == size
    totals = dict(cases=96, added_references=sum(r['added_reference'] for r in rows),
                  original_pages_after_grace=sum(r['surviving_original_page'] for r in rows),
                  file_ops_after_grace=sum(r['stored_file_ops_after_grace'] for r in rows),
                  visible_mutations=sum(r['visible_mutation'] for r in rows),
                  one_reference_after_close=sum(r['retired_refs'] == 1 for r in rows),
                  completed_graces=sum(r['grace_ns'] > 0 for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows),
                  eof_cases=sum(r['eof'] for r in rows), snapshots=864)
    assert totals == dict(cases=96, added_references=48, original_pages_after_grace=48, file_ops_after_grace=24,
                         visible_mutations=24, one_reference_after_close=96, completed_graces=96,
                         received_bytes=131328, eof_cases=96, snapshots=864)
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment', 'console_reassemblies', 'failure_stage', 'actual_refs', 'assumed_refs']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=96, total_original_pages_after_grace=48,
                             total_visible_mutations=24, total_file_ops_after_grace=24, total_received_bytes=131328))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=96, total_snapshots=864))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        if (a.run/'extract-first-failure.txt.gz').exists():
            failure = gzip.decompress((a.run/'extract-first-failure.txt.gz').read_bytes()).decode()
            assert "AssertionError: (48, 'before')" in failure and rows[48]['before_refs'] == 3
            writer.writerow(dict(run=str(a.run), record='host-extract-failure', index=48, failure_stage='initial-file-page-reference-count', actual_refs=3, assumed_refs=2))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'96 native KVM cases, three result records, {int((a.run/"extract-first-failure.txt.gz").exists())} host-extract failure and {len(inserted)} console reassemblies; {a.out.stat().st_size} bytes')
    print(totals)
    for kind in (0, 1):
        for method in (0, 1):
            selected = [r for r in rows if r['kind'] == kind and r['method'] == method]
            print('kind', kind, 'method', method, 'cases', len(selected),
                  'duplicate_ns', min(r['duplicate_ns'] for r in selected), max(r['duplicate_ns'] for r in selected),
                  'origin_close_ns', min(r['origin_ns'] for r in selected), max(r['origin_ns'] for r in selected),
                  'file_close_ns', min(r['file_ns'] for r in selected), max(r['file_ns'] for r in selected))
    print('grace_ns', min(r['grace_ns'] for r in rows), max(r['grace_ns'] for r in rows))
    for hold in (3, 20):
        selected = [r for r in rows if r['hold_ms'] == hold]
        print('hold_ms', hold, 'observed_hold_ns', min(r['observed_hold_ns'] for r in selected), max(r['observed_hold_ns'] for r in selected),
              'after_close_ns', min(r['after_close_ns'] for r in selected), max(r['after_close_ns'] for r in selected))


if __name__ == '__main__':
    main()
