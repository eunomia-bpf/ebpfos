#!/usr/bin/env python3
"""Extract native pipe-page sharing, stored operations and byte histories."""
import argparse
import csv
import gzip
from pathlib import Path
import re


ATTRS = ('slots', 'bytes', 'offset0', 'len0', 'flags0', 'source_match0', 'mapping0',
         'confirm0', 'release0', 'offset1', 'len1', 'flags1', 'source_match1',
         'mapping1', 'confirm1', 'release1', 'same_ops')


def expected_snapshot(buffers, source_open):
    # Each tuple describes an observed kind in this fixture, not a general classifier.
    # (offset, length, is_source_page, flags)
    result = dict.fromkeys(ATTRS, 0)
    result.update(slots=len(buffers), bytes=sum(b[1] for b in buffers),
                  source_match0=-1, source_match1=-1, same_ops=-1)
    for i, (offset, length, shared, flags) in enumerate(buffers):
        result.update({f'offset{i}': offset, f'len{i}': length, f'flags{i}': flags,
                       f'source_match{i}': int(shared) if source_open else -1,
                       f'mapping{i}': int(shared and source_open), f'confirm{i}': int(shared),
                       f'release{i}': 1})
    if len(buffers) == 2:
        result['same_ops'] = int(buffers[0][2] == buffers[1][2])
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) snapshots=(\d+) status=(\w+)', raw) == [('96', '480', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) merged=(\d+) source_aliases=(\d+) changed_reads=(\d+) closed_sources=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('96', '32', '48', '24', '48', '131712', 'pass')]
    patterns = (
        (3, r'(?<=before_offset1=0 b)\[\s*1\.423887\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=efore_len1=0)'),
        (3, r'(?<=efore_len1=0 bef)\[\s*1\.425753\] clocksource: Watchdog remote CPU 1 read timed out\r?\n(?=ore_flags1=0)'),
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
        assert len(pairs) == 103, (len(pairs), line)
        r = {k: v if k == 'drained_tail_hex' else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 96 and [r['index'] for r in rows] == list(range(96))
    for r in rows:
        method, seed, tail, mutate, closed, repeat = (r[k] for k in ('method', 'seed_bytes', 'tail_bytes', 'mutate', 'close_source', 'repeat'))
        assert method in (0, 1) and seed in (1, 7, 4096) and tail in (1, 7) and mutate in (0, 1) and closed in (0, 1) and repeat in (0, 1)
        assert r['index'] == method*48+(1, 7, 4096).index(seed)*16+(tail == 7)*8+mutate*4+closed*2+repeat
        offset = 17 if seed == 1 else 123 if seed == 7 else 0
        assert r['source_offset'] == offset and r['transferred'] == seed and r['writer_packet'] == 0
        merged = not method and seed+tail <= 4096
        first = (offset if method else 0, seed, bool(method), 0 if method else 16)
        before = [first]
        after = [(0, seed+tail, False, 16)] if merged else [first, (0, tail, False, 16)]
        if merged:
            remaining = [(1, seed+tail-1, False, 16)]
        elif seed == 1:
            remaining = [(0, tail, False, 16)]
        else:
            remaining = [(first[0]+1, seed-1, bool(method), first[3]), (0, tail, False, 16)]
        for prefix, buffers, source_open in (('before', before, True), ('after', after, True),
                                            ('ready', after, not closed), ('remaining', remaining, not closed)):
            expected = expected_snapshot(buffers, source_open)
            for attr in ATTRS:
                assert r[prefix+'_'+attr] == expected[attr], (r['index'], prefix, attr, r[prefix+'_'+attr], expected[attr])
        assert r['first_read'] == r['drain_reads'] == r['eof'] == 1
        assert r['first_byte'] == (64 if method and mutate else 35)
        assert r['drained_bytes'] == seed-1+tail and r['drained_seed'] == seed-1
        assert bytes.fromhex(r['drained_tail_hex']) == bytes(range(65, 65+tail))
        assert r['history_errors'] == r['source_errors'] == r['empty_slots'] == 0
        assert 0 < r['transfer_begin_ns'] <= r['transfer_end_ns'] <= r['write_begin_ns'] <= r['write_end_ns'] <= r['read_begin_ns'] <= r['read_end_ns']
        for name in ('transfer', 'write', 'mutate', 'close', 'read'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns']
        if mutate:
            assert r['write_end_ns'] <= r['mutate_begin_ns'] <= r['mutate_end_ns'] <= r['read_begin_ns']
        else:
            assert r['mutate_begin_ns'] == r['mutate_end_ns'] == r['mutate_ns'] == 0
        if closed:
            assert (r['mutate_end_ns'] if mutate else r['write_end_ns']) <= r['close_begin_ns'] <= r['close_end_ns'] <= r['read_begin_ns']
        else:
            assert r['close_begin_ns'] == r['close_end_ns'] == r['close_ns'] == 0
        r['merged'] = int(merged)
        r['shared_page'] = int(r['before_source_match0'] == 1)
        r['visible_mutation'] = int(r['first_byte'] == 64)
        r['mapping_detached'] = int(r['after_mapping0'] == 1 and r['ready_mapping0'] == 0)
        r['callback_after_source_close'] = int(closed and r['ready_confirm0'] == 1 and r['ready_release0'] == 1)
        r['received_bytes'] = r['first_read']+r['drained_bytes']
        r['unreturned_first'] = r['ready_bytes']-r['remaining_bytes']-r['first_read']
        assert r['unreturned_first'] == 0 and r['received_bytes'] == seed+tail
    totals = dict(cases=96, merged=sum(r['merged'] for r in rows),
                  shared_pages=sum(r['shared_page'] for r in rows),
                  visible_mutations=sum(r['visible_mutation'] for r in rows),
                  closed_sources=sum(r['close_source'] for r in rows),
                  detached_mappings=sum(r['mapping_detached'] for r in rows),
                  callbacks_after_source_close=sum(r['callback_after_source_close'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows),
                  received_tail_bytes=sum(r['tail_bytes'] for r in rows),
                  eof_cases=sum(r['eof'] for r in rows), snapshots=480)
    assert totals == dict(cases=96, merged=32, shared_pages=48, visible_mutations=24, closed_sources=48,
                         detached_mappings=24, callbacks_after_source_close=24, received_bytes=131712,
                         received_tail_bytes=384, eof_cases=96, snapshots=480)
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment', 'console_reassemblies']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=96, total_merged=32,
                             total_shared_pages=48, total_visible_mutations=24, total_closed_sources=48, total_received_bytes=131712))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=96, total_snapshots=480))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'96 native KVM cases, three result records and {len(inserted)} console reassemblies; {a.out.stat().st_size} bytes')
    print(totals)
    for method in (0, 1):
        for seed in (1, 7, 4096):
            selected = [r for r in rows if r['method'] == method and r['seed_bytes'] == seed]
            print('method', method, 'seed', seed, 'cases', len(selected),
                  'transfer_ns', min(r['transfer_ns'] for r in selected), max(r['transfer_ns'] for r in selected),
                  'tail_write_ns', min(r['write_ns'] for r in selected), max(r['write_ns'] for r in selected))
        selected = [r for r in rows if r['method'] == method and r['close_source']]
        print('method', method, 'close_ns', min(r['close_ns'] for r in selected), max(r['close_ns'] for r in selected))


if __name__ == '__main__':
    main()
