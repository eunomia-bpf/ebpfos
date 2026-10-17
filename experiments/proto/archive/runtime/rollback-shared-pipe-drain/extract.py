#!/usr/bin/env python3
"""Extract shared-pipe rollback bytes, native buffer snapshots and lost output."""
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
    assert not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('96', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) received_bytes=(\d+) discarded_bytes=(\d+) mismatches=(\d+) status=(\w+)', raw) == [('96', '192', '352', '48', 'pass')]
    # Two observed kernel messages split intact field names. Keep the raw
    # console and remove only these exact insertions from the parsing view.
    patterns = (
        (18, r'(?<=discarded_)\[\s*2\.643307\] clocksource: Watchdog remote CPU 2 read timed out\r?\n(?=lo=)'),
        (91, r'(?<=other_errn)\[\s*4\.131643\] PX1_RESULT cases=96 status=pass\r?\n(?=o=0 other_begin_ns=)'),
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
        pairs = re.findall(r'(\w+)=([^\s]+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 45, (len(pairs), line)
        r = {k: ('' if v == 'none' else v) if k == 'received_hex' else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 96 and [r['index'] for r in rows] == list(range(96))
    for r in rows:
        method, order, own_size, other_size, pattern, repeat = (r[k] for k in ('method', 'order', 'own_bytes', 'other_bytes', 'pattern', 'repeat'))
        assert method in range(3) and order in range(2) and own_size in (1, 7) and other_size in (1, 5) and pattern in range(2) and repeat in range(2)
        assert r['index'] == method*32 + order*16 + (own_size == 7)*8 + (other_size == 5)*4 + pattern*2 + repeat
        own = bytes((90-i if pattern else 65+i) for i in range(own_size))
        other = bytes((112-i if pattern else 107+i) for i in range(other_size))
        queued = other if method == 2 else other+own if order else own+other
        discarded = (r['discarded_lo'].to_bytes(8, 'little')+r['discarded_hi'].to_bytes(8, 'little'))[:r['discarded_bytes']]
        observed = bytes.fromhex(r['received_hex'])
        expected_discard = queued if method == 0 else queued[:own_size] if method == 1 else b''
        assert discarded == expected_discard
        assert observed == queued[len(discarded):]
        assert r['discarded_bytes'] == len(discarded) and r['received_bytes'] == len(observed)
        assert r['own_write'] == (0 if method == 2 else own_size)
        assert r['other_write'] == other_size and r['other_errno'] == 0
        assert r['discard_calls'] == (2 if method == 0 else 1 if method == 1 else 0)
        assert r['discard_result'] == (-11 if method == 0 else own_size if method == 1 else 0)
        assert r['failure'] == -5 and r['abort_errno'] == 5 and r['errors'] == r['child_exit'] == 0 and r['eof'] == 1
        assert (r['candidate_generation'], r['candidate_counter']) == (2, 100+own_size)
        assert r['candidate_status'] == (-115 if method == 2 else 0)
        assert r['candidate_result'] == (-1 if method == 2 else own_size)
        assert (r['restored_generation'], r['restored_counter'], r['restored_status'], r['restored_result']) == (1, 100, -115, -1)
        assert (r['before_slots'], r['before_bytes'], r['before_flags']) == (1, len(queued), 16)
        assert r['after_slots'] == int(bool(observed)) and r['after_bytes'] == len(observed)
        assert r['before_bytes'] == r['own_write']+r['other_write']
        assert r['after_bytes'] == r['before_bytes']-r['discarded_bytes']
        assert 0 < r['other_begin_ns'] <= r['other_end_ns'] <= r['joined_ns'] <= r['rollback_begin_ns'] <= r['rollback_end_ns']
        assert r['write_ns'] == r['write_end_ns']-r['write_begin_ns']
        assert r['other_ns'] == r['other_end_ns']-r['other_begin_ns']
        assert r['rollback_ns'] == r['rollback_end_ns']-r['rollback_begin_ns']
        if method == 2:
            assert r['write_begin_ns'] == r['write_end_ns'] == r['write_ns'] == 0
        else:
            assert 0 < r['write_begin_ns'] <= r['write_end_ns'] <= r['joined_ns']
            if order:
                assert r['other_end_ns'] <= r['write_begin_ns']
            else:
                assert r['write_end_ns'] <= r['other_begin_ns']
        r['own_hex'] = own.hex()
        r['other_hex'] = other.hex()
        r['discarded_hex'] = discarded.hex()
        r['lost_other_bytes'] = sum(97 <= c <= 122 for c in discarded)
        r['leaked_own_bytes'] = sum(65 <= c <= 90 for c in observed)
        assert r['lost_other_bytes'] == other_size-sum(97 <= c <= 122 for c in observed)
    controls = {tuple(r[k] for k in ('order', 'own_bytes', 'other_bytes', 'pattern', 'repeat')): r for r in rows if r['method'] == 2}
    for r in rows:
        b = controls[tuple(r[k] for k in ('order', 'own_bytes', 'other_bytes', 'pattern', 'repeat'))]
        r['control_received_hex'] = b['received_hex']
        r['history_differs'] = int(r['received_hex'] != b['received_hex'])
        r['length_matches_control'] = int(r['received_bytes'] == b['received_bytes'])
    totals = dict(cases=96, restored=sum(r['restored_counter'] == 100 for r in rows),
                  merged_two_writer_cases=sum(r['method'] != 2 and r['before_slots'] == 1 for r in rows),
                  own_written_bytes=sum(r['own_write'] for r in rows), other_written_bytes=sum(r['other_write'] for r in rows),
                  discarded_bytes=sum(r['discarded_bytes'] for r in rows), received_bytes=sum(r['received_bytes'] for r in rows),
                  mismatches=sum(r['history_differs'] for r in rows), lost_other_bytes=sum(r['lost_other_bytes'] for r in rows),
                  leaked_own_bytes=sum(r['leaked_own_bytes'] for r in rows),
                  same_length_bad=sum(r['length_matches_control'] and r['history_differs'] for r in rows), eof_cases=sum(r['eof'] for r in rows))
    assert totals == dict(cases=96, restored=96, merged_two_writer_cases=64, own_written_bytes=256, other_written_bytes=288,
                         discarded_bytes=352, received_bytes=192, mismatches=48, lost_other_bytes=128, leaked_own_bytes=32,
                         same_length_bad=16, eof_cases=96)
    fields = ['run', 'record'] + list(rows[0]) + ['inserted_fragment', 'console_reassemblies'] + ['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=96, total_received_bytes=192,
                             total_discarded_bytes=352, total_mismatches=48))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=96))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'96 native KVM cases, three result/totals records and {len(inserted)} console reassemblies; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
