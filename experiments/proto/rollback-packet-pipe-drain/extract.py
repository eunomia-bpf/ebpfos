#!/usr/bin/env python3
"""Extract packet rollback reads and the bytes actually removed from the pipe."""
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
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('192', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) received_bytes=(\d+) discarded_bytes=(\d+) removed_bytes=(\d+) mismatches=(\d+) status=(\w+)', raw) == [('192', '400', '672', '688', '96', 'pass')]
    # Three observed kernel messages split intact field names or a number.
    # Remove only these exact insertions from the parsing view, keeping raw.
    patterns = (
        (1, r'(?<=restored_stat)\[\s*1\.305071\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=us=-115)'),
        (54, r'(?<=write_end_ns=202)\[\s*2\.435346\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=2676680 write_ns=)'),
        (189, r'(?<=candidate_gener)\[\s*5\.268324\] PX1_RESULT cases=192 status=pass\r?\n(?=ation=2)'),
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
        assert len(pairs) == 47, (len(pairs), line)
        r = {k: ('' if v == 'none' else v) if k == 'received_hex' else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 192 and [r['index'] for r in rows] == list(range(192))
    for r in rows:
        method, packet, order, own_size, other_size, pattern, repeat = (r[k] for k in ('method', 'packet', 'order', 'own_bytes', 'other_bytes', 'pattern', 'repeat'))
        assert method in range(3) and packet in range(2) and order in range(2) and own_size in (1, 7) and other_size in (1, 5) and pattern in range(2) and repeat in range(2)
        assert r['index'] == method*64 + packet*32 + order*16 + (own_size == 7)*8 + (other_size == 5)*4 + pattern*2 + repeat
        own = bytes((90-i if pattern else 65+i) for i in range(own_size))
        other = bytes((112-i if pattern else 107+i) for i in range(other_size))
        queued = other if method == 2 else other+own if order else own+other
        copied = (r['discarded_lo'].to_bytes(8, 'little')+r['discarded_hi'].to_bytes(8, 'little'))[:r['discarded_bytes']]
        observed = bytes.fromhex(r['received_hex'])
        if method == 0:
            expected_copied, expected_removed, expected_observed = queued, len(queued), b''
        elif method == 1:
            if packet:
                first = other if order else own
                expected_copied = first[:own_size]
                expected_removed = len(first)
                expected_observed = own if order else other
            else:
                expected_copied, expected_removed, expected_observed = queued[:own_size], own_size, queued[own_size:]
        else:
            expected_copied, expected_removed, expected_observed = b'', 0, other
        assert copied == expected_copied and observed == expected_observed
        assert r['discarded_bytes'] == len(copied) and r['removed_bytes'] == expected_removed and r['received_bytes'] == len(observed)
        assert r['own_write'] == (0 if method == 2 else own_size)
        assert r['other_write'] == other_size and r['other_errno'] == 0
        expected_calls = (3 if packet else 2) if method == 0 else int(method == 1)
        assert r['discard_calls'] == expected_calls
        assert r['discard_result'] == (-11 if method == 0 else len(copied) if method == 1 else 0)
        assert r['failure'] == -5 and r['abort_errno'] == 5 and r['errors'] == r['child_exit'] == 0 and r['eof'] == 1
        assert (r['candidate_generation'], r['candidate_counter']) == (2, 100+own_size)
        assert r['candidate_status'] == (-115 if method == 2 else 0)
        assert r['candidate_result'] == (-1 if method == 2 else own_size)
        assert (r['restored_generation'], r['restored_counter'], r['restored_status'], r['restored_result']) == (1, 100, -115, -1)
        assert r['before_slots'] == (2 if packet and method != 2 else 1)
        assert r['before_bytes'] == len(queued) and r['before_flags'] == (8 if packet else 16)
        assert r['after_slots'] == int(bool(observed)) and r['after_bytes'] == len(observed)
        assert r['before_bytes'] == r['own_write']+r['other_write']
        assert r['after_bytes'] == r['before_bytes']-r['removed_bytes']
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
        r['copied_hex'] = copied.hex()
        r['lost_other_bytes'] = other_size-sum(97 <= c <= 122 for c in observed)
        r['leaked_own_bytes'] = sum(65 <= c <= 90 for c in observed)
        r['unreported_bytes'] = r['removed_bytes']-r['discarded_bytes']
    controls = {tuple(r[k] for k in ('packet', 'order', 'own_bytes', 'other_bytes', 'pattern', 'repeat')): r for r in rows if r['method'] == 2}
    for r in rows:
        b = controls[tuple(r[k] for k in ('packet', 'order', 'own_bytes', 'other_bytes', 'pattern', 'repeat'))]
        r['control_received_hex'] = b['received_hex']
        r['history_differs'] = int(r['received_hex'] != b['received_hex'])
        r['length_matches_control'] = int(r['received_bytes'] == b['received_bytes'])
    totals = dict(cases=192, restored=sum(r['restored_counter'] == 100 for r in rows),
                  packet_two_buffer_cases=sum(r['packet'] and r['method'] != 2 and r['before_slots'] == 2 for r in rows),
                  copied_bytes=sum(r['discarded_bytes'] for r in rows), removed_bytes=sum(r['removed_bytes'] for r in rows),
                  unreported_bytes=sum(r['unreported_bytes'] for r in rows), received_bytes=sum(r['received_bytes'] for r in rows),
                  mismatches=sum(r['history_differs'] for r in rows), lost_other_bytes=sum(r['lost_other_bytes'] for r in rows),
                  leaked_own_bytes=sum(r['leaked_own_bytes'] for r in rows),
                  truncated_packet_cases=sum(r['unreported_bytes'] > 0 for r in rows),
                  short_packet_reads=sum(r['packet'] and r['method'] == 1 and 0 < r['discard_result'] < r['own_bytes'] for r in rows),
                  same_length_bad=sum(r['length_matches_control'] and r['history_differs'] for r in rows), eof_cases=sum(r['eof'] for r in rows))
    assert totals == dict(cases=192, restored=192, packet_two_buffer_cases=64, copied_bytes=672, removed_bytes=688,
                         unreported_bytes=16, received_bytes=400, mismatches=96, lost_other_bytes=272, leaked_own_bytes=96,
                         truncated_packet_cases=4, short_packet_reads=8, same_length_bad=20, eof_cases=192)
    fields = ['run', 'record'] + list(rows[0]) + ['inserted_fragment', 'console_reassemblies'] + ['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=192, total_received_bytes=400,
                             total_copied_bytes=672, total_removed_bytes=688, total_mismatches=96))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=192))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'192 native KVM cases, three result/totals records and {len(inserted)} console reassemblies; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
