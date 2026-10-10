#!/usr/bin/env python3
"""Extract actual native cancellation results and complete pipe byte histories."""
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
    raw = gzip.decompress((a.run / 'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL', 'PX1_SETUP_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('128', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) retries=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('128', '48', '576', 'pass')]
    # One observed watchdog message split row 19 at this exact field boundary.
    # Keep the original console; remove only its insertion from the parsing view.
    pattern = r'(?<=cancel_ns=)\[\s*3\.120064\] clocksource: Watchdog remote CPU 3 read timed out\r?\n(?=1070 snapshot_ns=2728036470)'
    matches = list(re.finditer(pattern, raw))
    assert len(matches) <= 1
    inserted = []
    parsed = raw
    for match in matches:
        index = int(re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1])
        assert index == 19
        inserted.append((index, match.group()))
        parsed = parsed.replace(match.group(), '', 1)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=([^\s]+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 42, (len(pairs), line)
        r = {k: v if k == 'received_hex' else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 128 and [r['index'] for r in rows] == list(range(128))
    for r in rows:
        phase, policy, size, byte, hold, repeat = (r[k] for k in ('phase', 'policy', 'bytes', 'byte', 'hold_ms', 'repeat'))
        assert phase in range(4) and policy in range(2) and size in (1, 7) and byte in (65, 90) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == phase*32 + policy*16 + (size == 7)*8 + (byte == 90)*4 + (hold == 20)*2 + repeat
        pending = int(phase in (0, 3))
        retry = int(phase == 0 or (phase == 3 and policy == 0))
        assert r['cancel_return'] == r['cancel_done_snapshot'] == pending
        assert r['entered_snapshot'] == int(phase != 0) and r['wrote_snapshot'] == int(phase >= 2)
        assert r['finished_snapshot'] == int(phase == 3)
        assert r['status_snapshot'] == (0 if phase == 3 else -115)
        assert r['result_snapshot'] == (size if phase == 3 else -1)
        assert r['cancel_state'] == (0 if pending else 2) and r['cancel_on_cpu'] == 0
        assert r['entered_final'] == r['wrote_final'] == r['finished_final'] == int(phase != 0)
        assert r['producer_write'] == (size if phase else 0)
        assert r['retried'] == retry and r['retry_write'] == retry*size
        assert r['final_status'] == 0 and r['final_result'] == size
        assert r['work_pending_final'] == r['work_busy_final'] == r['errors'] == 0
        assert r['eof'] == 1
        observed = bytes.fromhex(r['received_hex'])
        assert observed == bytes([byte])*size*(1 + int(phase == 3 and policy == 0))
        assert r['received_bytes'] == len(observed) and r['copies'] == len(observed)//size
        assert 0 < r['cancel_begin_ns'] <= r['cancel_end_ns']
        assert 0 < r['snapshot_ns'] <= r['release_ns']
        assert r['cancel_ns'] == r['cancel_end_ns']-r['cancel_begin_ns']
        assert r['write_ns'] == r['write_end_ns']-r['write_begin_ns']
        assert r['retry_ns'] == r['retry_end_ns']-r['retry_begin_ns']
        if pending:
            assert r['cancel_end_ns'] <= r['snapshot_ns']
        else:
            assert r['cancel_begin_ns'] <= r['snapshot_ns'] <= r['release_ns'] <= r['cancel_end_ns']
        if phase == 0:
            assert r['write_begin_ns'] == r['write_end_ns'] == r['write_ns'] == 0
        else:
            assert 0 < r['write_begin_ns'] <= r['write_end_ns'] <= r['cancel_end_ns']
            if phase == 1:
                assert r['release_ns'] <= r['write_begin_ns']
            else:
                assert r['write_end_ns'] <= r['cancel_begin_ns']
        if retry:
            assert r['cancel_end_ns'] <= r['retry_begin_ns']
            assert r['release_ns'] <= r['retry_begin_ns'] <= r['retry_end_ns']
        else:
            assert r['retry_begin_ns'] == r['retry_end_ns'] == r['retry_ns'] == 0
    controls = {tuple(r[k] for k in ('phase', 'bytes', 'byte', 'hold_ms', 'repeat')): r for r in rows if r['policy'] == 1}
    for r in rows:
        b = controls[tuple(r[k] for k in ('phase', 'bytes', 'byte', 'hold_ms', 'repeat'))]
        r['control_received_hex'] = b['received_hex']
        r['duplicated_bytes'] = r['received_bytes']-b['received_bytes']
        assert r['received_hex'] == b['received_hex']*r['copies']
    totals = dict(cases=len(rows), cancelled_pending=sum(r['cancel_return'] for r in rows),
                  blocked_cancellers=sum(r['cancel_state'] == 2 for r in rows),
                  retries=sum(r['retried'] for r in rows), producer_bytes=sum(r['producer_write'] for r in rows),
                  retry_bytes=sum(r['retry_write'] for r in rows), received_bytes=sum(r['received_bytes'] for r in rows),
                  duplicate_cases=sum(r['copies'] == 2 for r in rows), duplicated_bytes=sum(r['duplicated_bytes'] for r in rows),
                  successful_final=sum(r['final_status'] == 0 and r['final_result'] == r['bytes'] for r in rows),
                  eof_cases=sum(r['eof'] for r in rows))
    assert totals == dict(cases=128, cancelled_pending=64, blocked_cancellers=64, retries=48,
                         producer_bytes=384, retry_bytes=192, received_bytes=576, duplicate_cases=16,
                         duplicated_bytes=64, successful_final=128, eof_cases=128)
    fields = ['run', 'record'] + list(rows[0]) + ['inserted_fragment', 'total_console_reassemblies'] + ['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=128, total_retries=48, total_received_bytes=576))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=128))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for index, fragment in inserted:
            writer.writerow(dict(run=str(a.run), record='console-reassembly', index=index,
                                 inserted_fragment=fragment.rstrip(), total_console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(f'128 native KVM cases, client/module results, derived totals and {len(inserted)} console reassemblies; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
