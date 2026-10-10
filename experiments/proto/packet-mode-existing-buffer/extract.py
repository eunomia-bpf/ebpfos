#!/usr/bin/env python3
"""Extract actual pipe buffers and reads across native packet-mode changes."""
import argparse
import csv
import gzip
from pathlib import Path
import re


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(s in raw for s in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) snapshots=(\d+) status=(\w+)', raw) == [('96', '384', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) merged=(\d+) changed_merged=(\d+) discarded_seed=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('96', '32', '16', '32808', '98904', 'pass')]
    # Only two observed insertions; retain them as CSV records and keep raw intact.
    patterns = (
        (6, r'(?<=eof=1 em)\[\s*1\.377557\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=pty_slots=0)'),
        (52, r'(?<=repeat=0 request=1 )\[\s*2\.374722\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=writer_mode=0)'),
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
        assert len(pairs) == 50, (len(pairs), line)
        r = {k: ('' if v == 'none' else v) if k.endswith('_hex') else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 96 and [r['index'] for r in rows] == list(range(96))
    for r in rows:
        initial, final, seed, tail, large, repeat = (r[k] for k in ('initial', 'final', 'seed_bytes', 'tail_bytes', 'large_read', 'repeat'))
        assert initial in (0, 1) and final in (0, 1) and seed in (1, 7, 4096) and tail in (1, 7) and large in (0, 1) and repeat in (0, 1)
        assert r['index'] == initial*48+final*24+(1, 7, 4096).index(seed)*8+(tail == 7)*4+large*2+repeat
        merged = not initial and seed+tail <= 4096
        assert r['writer_mode'] == final and r['request'] == (8192 if large else 1)
        assert (r['before_slots'], r['before_bytes'], r['before_len0'], r['before_flags0'], r['before_len1'], r['before_flags1']) == (1, seed, seed, 8 if initial else 16, 0, 0)
        assert r['after_slots'] == (1 if merged else 2) and r['after_bytes'] == seed+tail
        assert r['after_len0'] == (seed+tail if merged else seed) and r['after_flags0'] == r['before_flags0']
        assert r['after_len1'] == (0 if merged else tail) and r['after_flags1'] == (0 if merged else 8 if final else 16)
        first_tail = bytes(range(65, 65+tail)) if large and not initial else b''
        drained_tail = b'' if first_tail else bytes(range(65, 65+tail))
        assert bytes.fromhex(r['first_tail_hex']) == first_tail and bytes.fromhex(r['drained_tail_hex']) == drained_tail
        assert r['first_seed'] == (seed if large else 1)
        assert r['first_read'] == r['first_seed']+len(first_tail)
        assert r['drained_seed'] == (seed-1 if not initial and not large else 0)
        assert r['drained_bytes'] == r['drained_seed']+len(drained_tail)
        assert r['drain_reads'] == int(bool(initial or not large))
        assert r['discarded_seed'] == (seed-1 if initial and not large else 0)
        assert r['history_errors'] == r['empty_slots'] == 0 and r['eof'] == 1
        assert r['remaining_bytes'] == r['drained_bytes']
        if large and not initial:
            expected = (0, 0, 0, 0, 0)
        elif initial:
            expected = (1, tail, 8 if final else 16, 0, 0)
        elif merged:
            expected = (1, seed+tail-1, 16, 0, 0)
        else:
            expected = (2, seed-1, 16, tail, 8 if final else 16)
        assert (r['remaining_slots'], r['remaining_len0'], r['remaining_flags0'], r['remaining_len1'], r['remaining_flags1']) == expected
        assert 0 < r['seed_begin_ns'] <= r['seed_end_ns'] <= r['change_begin_ns'] <= r['change_end_ns'] <= r['write_begin_ns'] <= r['write_end_ns'] <= r['read_begin_ns'] <= r['read_end_ns']
        for name in ('seed', 'change', 'write', 'read'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns']
        r['mode_changed'] = int(initial != final)
        r['merged'] = int(merged)
        r['changed_merged'] = int(merged and initial != final)
        r['different_buffer_flags'] = int(r['after_slots'] == 2 and r['after_flags0'] != r['after_flags1'])
        r['removed_first'] = r['after_bytes']-r['remaining_bytes']
        r['unreturned_first'] = r['removed_first']-r['first_read']
        assert r['unreturned_first'] == r['discarded_seed']
        r['received_bytes'] = r['first_read']+r['drained_bytes']
        assert r['received_bytes'] == seed+tail-r['discarded_seed']
    totals = dict(cases=len(rows), mode_changes=sum(r['mode_changed'] for r in rows),
                  merged=sum(r['merged'] for r in rows), changed_merged=sum(r['changed_merged'] for r in rows),
                  different_buffer_flags=sum(r['different_buffer_flags'] for r in rows),
                  written_bytes=sum(r['seed_bytes']+r['tail_bytes'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows),
                  received_tail_bytes=sum(r['tail_bytes'] for r in rows),
                  discarded_seed=sum(r['discarded_seed'] for r in rows),
                  eof_cases=sum(r['eof'] for r in rows), snapshots=384)
    assert totals == dict(cases=96, mode_changes=48, merged=32, changed_merged=16, different_buffer_flags=32,
                         written_bytes=131712, received_bytes=98904, received_tail_bytes=384,
                         discarded_seed=32808, eof_cases=96, snapshots=384)
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment', 'console_reassemblies']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=96, total_merged=32,
                             total_changed_merged=16, total_discarded_seed=32808, total_received_bytes=98904))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=96, total_snapshots=384))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'96 native KVM cases, three result records and {len(inserted)} console reassemblies; {a.out.stat().st_size} bytes')
    print(totals)
    for initial in (0, 1):
        for final in (0, 1):
            for full in (0, 1):
                selected = [r for r in rows if r['initial'] == initial and r['final'] == final and (r['seed_bytes'] == 4096) == bool(full)]
                print('initial', initial, 'final', final, 'full', full, 'cases', len(selected),
                      'tail_write_ns', min(r['write_ns'] for r in selected), max(r['write_ns'] for r in selected))
    for changed in (0, 1):
        selected = [r for r in rows if r['mode_changed'] == changed]
        print('mode_changed', changed, 'fcntl_ns', min(r['change_ns'] for r in selected), max(r['change_ns'] for r in selected))


if __name__ == '__main__':
    main()
