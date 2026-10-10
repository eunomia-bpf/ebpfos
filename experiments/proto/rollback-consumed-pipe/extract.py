#!/usr/bin/env python3
"""Extract local rollback state and the separate reader's complete pipe history."""
import argparse
import csv
import gzip
from pathlib import Path
import re


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--failed-run', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('72', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) received_bytes=(\d+) discarded_bytes=(\d+) mismatches=(\d+) status=(\w+)', raw) == [('72', '424', '56', '40', 'pass')]
    # Remove only the observed watchdog insertion from the parsing view.
    # Both data fragments remain present in the original compressed console.
    pattern = r'(?<=retry_end_ns=)\[\s*3\.131992\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=\d+ retry_ns=)'
    matches = list(re.finditer(pattern, raw))
    assert len(matches) <= 1
    parsed = raw
    inserted = []
    for match in matches:
        index = int(re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1])
        assert index == 53
        inserted.append((index, match.group()))
        parsed = parsed.replace(match.group(), '', 1)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=([^\s]+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 47, (len(pairs), line)
        r = {k: ('' if v == 'none' else v) if k.endswith('_hex') else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 72 and [r['index'] for r in rows] == list(range(72))
    for r in rows:
        method, size, pattern, consume, repeat = (r[k] for k in ('method', 'bytes', 'pattern', 'consume', 'repeat'))
        assert method in range(3) and size in (1, 7) and pattern in range(2) and consume in range(3) and repeat in range(2)
        assert r['index'] == method*24 + (size == 7)*12 + consume*4 + pattern*2 + repeat
        payload = bytes((90-i if pattern else 65+i) for i in range(size))
        planned = 0 if consume == 0 else 1 if consume == 1 else size
        early = bytes.fromhex(r['early_hex'])
        observed = bytes.fromhex(r['received_hex'])
        assert early == payload[:0 if method == 2 else planned]
        assert r['early_bytes'] == len(early)
        assert r['early_errno'] == (11 if method == 2 and planned else 0)
        assert r['initial_write'] == (0 if method == 2 else size) and r['retry_write'] == size
        assert (r['candidate_generation'], r['candidate_counter']) == (2, 100+size)
        assert r['candidate_status'] == (-115 if method == 2 else 0)
        assert r['candidate_result'] == (-1 if method == 2 else size)
        assert (r['restored_generation'], r['restored_counter'], r['restored_status'], r['restored_result']) == (1, 100, -115, -1)
        assert (r['final_generation'], r['final_counter'], r['final_status'], r['final_result']) == (1, 100+size, 0, size)
        assert r['failure'] == -5 and r['abort_errno'] == 5 and r['errors'] == r['child_exit'] == 0 and r['eof'] == 1
        discarded = r['discarded_packed'].to_bytes(8, 'little')[:r['discarded_bytes']]
        assert discarded == (payload[len(early):] if method == 1 else b'')
        assert r['discarded_bytes'] == len(discarded)
        assert r['discard_calls'] == (1+int(bool(discarded)) if method == 1 else 0)
        assert r['discard_terminal'] == (-11 if method == 1 else 0)
        if method != 1:
            assert r['discarded_packed'] == 0
        assert observed == (payload+payload if method == 0 else early+payload if method == 1 else payload)
        assert r['received_bytes'] == len(observed)
        assert r['received_bytes'] == r['initial_write']+r['retry_write']-r['discarded_bytes']
        assert 0 < r['ack_ns'] <= r['rollback_begin_ns'] <= r['rollback_end_ns'] <= r['retry_begin_ns'] <= r['retry_end_ns']
        assert r['initial_ns'] == r['initial_end_ns']-r['initial_begin_ns']
        assert r['rollback_ns'] == r['rollback_end_ns']-r['rollback_begin_ns']
        assert r['retry_ns'] == r['retry_end_ns']-r['retry_begin_ns']
        assert r['early_ns'] == r['early_end_ns']-r['early_begin_ns']
        if method == 2:
            assert r['initial_begin_ns'] == r['initial_end_ns'] == r['initial_ns'] == 0
        else:
            assert 0 < r['initial_begin_ns'] <= r['initial_end_ns'] <= r['ack_ns']
        if planned:
            assert 0 < r['early_begin_ns'] <= r['early_end_ns'] <= r['ack_ns']
            if method != 2:
                assert r['initial_end_ns'] <= r['early_begin_ns']
        else:
            assert r['early_begin_ns'] == r['early_end_ns'] == r['early_ns'] == 0
        r['payload_hex'] = payload.hex()
        r['discarded_hex'] = discarded.hex()
    controls = {tuple(r[k] for k in ('bytes', 'pattern', 'consume', 'repeat')): r for r in rows if r['method'] == 2}
    for r in rows:
        b = controls[tuple(r[k] for k in ('bytes', 'pattern', 'consume', 'repeat'))]
        r['control_received_hex'] = b['received_hex']
        r['history_differs'] = int(r['received_hex'] != b['received_hex'])
        r['duplicated_bytes'] = r['received_bytes']-b['received_bytes']
    totals = dict(cases=72, restored=sum(r['restored_counter'] == 100 for r in rows),
                  successful_final=sum(r['final_status'] == 0 and r['final_result'] == r['bytes'] for r in rows),
                  initial_bytes=sum(r['initial_write'] for r in rows), retry_bytes=sum(r['retry_write'] for r in rows),
                  early_bytes=sum(r['early_bytes'] for r in rows), discarded_bytes=sum(r['discarded_bytes'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), mismatches=sum(r['history_differs'] for r in rows),
                  duplicated_bytes=sum(r['duplicated_bytes'] for r in rows), eof_cases=sum(r['eof'] for r in rows))
    assert totals == dict(cases=72, restored=72, successful_final=72, initial_bytes=192, retry_bytes=288,
                         early_bytes=80, discarded_bytes=56, received_bytes=424, mismatches=40, duplicated_bytes=136, eof_cases=72)
    failure = None
    if a.failed_run:
        build = gzip.decompress((a.failed_run/'build.log.gz').read_bytes()).decode()
        source = gzip.decompress((a.failed_run/'failed-client.cpp.gz').read_bytes()).decode()
        assert 'sizeof(final.data)-size_t(final.bytes)' in source
        assert 'writing 64 or more bytes into a region of size 32' in build
        assert '[-Werror=stringop-overflow=]' in build
        assert not (a.failed_run/'console.log.gz').exists()
        failure = dict(run=str(a.failed_run), record='build-failure', build_stage='client-compile',
                       build_diagnostics=build.count('error:'), reported_write_lower_bound=64,
                       reported_destination_bytes=32, total_cases=0)
    fields = ['run', 'record'] + list(rows[0]) + ['inserted_fragment', 'console_reassemblies', 'build_stage',
              'build_diagnostics', 'reported_write_lower_bound', 'reported_destination_bytes'] + ['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=72, total_received_bytes=424,
                             total_discarded_bytes=56, total_mismatches=40))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=72))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), console_reassemblies=1))
        if failure:
            writer.writerow(failure)
    assert a.out.stat().st_size <= 1_000_000
    print(f'72 native KVM cases, three result/totals records, {len(inserted)} console reassemblies, {int(bool(failure))} build failures; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
