#!/usr/bin/env python3
"""Extract native completion retries and the complete received pipe byte history."""
import argparse
import csv
import gzip
from pathlib import Path
import re

MAX = 4294967295


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run / 'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL', 'PX1_SETUP_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    module = re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw)
    assert module == [('48', 'pass')]
    clients = re.findall(r'PX1_CLIENT cases=(\d+) retries=(\d+) received_bytes=(\d+) status=(\w+)', raw)
    assert clients == [('48', '16', '256', 'pass')]
    # Two observed kernel-message insertions split known field boundaries.
    # Remove only those messages from the parsing view, preserving their
    # fragments and the untouched console. Numeric values are never supplied.
    patterns = (
        r'(?<=empty_new=)\[\s*\d+\.\d+\] PX1_RESULT cases=48 status=pass\r?\n(?=1 errors=0)',
        r'(?<=final_statu)\[\s*\d+\.\d+\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=s=0 final_result=7)',
    )
    inserted = []
    parsed = raw
    for pattern in patterns:
        matches = list(re.finditer(pattern, raw))
        assert len(matches) <= 1
        for match in matches:
            index = int(re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1])
            fragment = match.group()
            inserted.append((index, fragment))
            parsed = parsed.replace(fragment, '', 1)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=([^\s]+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 49, (len(pairs), line)
        r = {k: v if k == 'received_hex' else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        method, size, byte, all_, repeat = (r[k] for k in ('method', 'bytes', 'byte', 'all', 'repeat'))
        assert method in range(3) and size in (1, 7) and byte in (65, 90) and all_ in (0, 1) and repeat in (0, 1)
        assert r['index'] == method * 16 + (size == 7) * 8 + (byte == 90) * 4 + all_ * 2 + repeat
        retry = int(method == 1)
        assert r['captured_old'] == 1 and r['write_old'] == int(method != 2)
        assert r['signal_old'] == int(method == 0) and r['same_owner'] == 1 - retry
        assert (r['target_waiters'], r['queued'], r['parked_state'], r['parked_on_cpu']) == (1, 1, 2, 0)
        assert 0 < r['remaining'] <= 100
        assert r['first_status'] == (-115 if retry else 0) and r['first_result'] == (-1 if retry else size)
        assert r['old_status'] == (-115 if method == 2 else 0) and r['retried'] == retry
        assert r['producer_write'] == size and r['retry_write'] == retry * size
        assert r['final_status'] == 0 and r['final_result'] == size
        assert r['old_final_status'] == (-115 if method == 2 else 0)
        assert r['old_final_result'] == (-1 if method == 2 else size)
        assert r['old_done'] == (MAX if method == 0 and all_ else 0)
        assert r['new_done'] == (MAX if method and all_ else 0)
        assert r['empty_old'] == r['empty_new'] == r['eof'] == 1 and r['errors'] == 0
        observed = bytes.fromhex(r['received_hex'])
        assert observed == bytes([byte]) * size * (1 + retry)
        assert r['received_bytes'] == len(observed) and r['copies'] == 1 + retry
        assert 0 < r['transfer_begin_ns'] <= r['transfer_end_ns'] <= r['wait_begin_ns'] <= r['release_ns'] <= r['effect_begin_ns'] <= r['effect_end_ns'] <= r['signal_begin_ns'] <= r['wait_end_ns']
        assert r['signal_begin_ns'] <= r['signal_end_ns']
        assert r['transfer_ns'] == r['transfer_end_ns'] - r['transfer_begin_ns']
        assert r['effect_ns'] == r['effect_end_ns'] - r['effect_begin_ns']
        assert r['wait_ns'] == r['wait_end_ns'] - r['wait_begin_ns']
        assert r['retry_ns'] == r['retry_end_ns'] - r['retry_begin_ns']
        if retry:
            assert r['wait_end_ns'] <= r['retry_begin_ns'] <= r['retry_end_ns']
        else:
            assert r['retry_begin_ns'] == r['retry_end_ns'] == r['retry_ns'] == 0
    baseline = {tuple(r[k] for k in ('bytes', 'byte', 'all', 'repeat')): r for r in rows if r['method'] == 0}
    for r in rows:
        b = baseline[tuple(r[k] for k in ('bytes', 'byte', 'all', 'repeat'))]
        r['baseline_received_hex'] = b['received_hex']
        r['duplicated_bytes'] = r['received_bytes'] - b['received_bytes']
        assert r['received_hex'] == b['received_hex'] * r['copies']
    totals = dict(cases=48, delivered=sum(r['remaining'] > 0 for r in rows), retries=sum(r['retried'] for r in rows),
                  producer_bytes=sum(r['producer_write'] for r in rows), retry_bytes=sum(r['retry_write'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), duplicated_bytes=sum(r['duplicated_bytes'] for r in rows),
                  successful_final=sum(r['final_status'] == 0 and r['final_result'] == r['bytes'] for r in rows),
                  eof_cases=sum(r['eof'] for r in rows), console_reassemblies=len(inserted))
    assert {k: v for k, v in totals.items() if k != 'console_reassemblies'} == dict(cases=48, delivered=48, retries=16,
        producer_bytes=192, retry_bytes=64, received_bytes=256, duplicated_bytes=64, successful_final=48, eof_cases=48)
    fields = ['run', 'record'] + list(rows[0]) + ['inserted_fragment'] + ['total_' + k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=48, total_retries=16, total_received_bytes=256))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=48))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_' + k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index, inserted_fragment=fragment.rstrip(), total_console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'48 KVM cases, client/module results, derived totals and {len(inserted)} console reassembly record; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
