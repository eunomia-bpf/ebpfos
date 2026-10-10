#!/usr/bin/env python3
"""Extract native pipe buffer modes, reader observations and elapsed times."""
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
    assert re.findall(r'PX1_RESULT cases=(\d+) status=(\w+)', raw) == [('64', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) mixed_writes=(\d+) tail_missing=(\d+) status=(\w+)', raw) == [('64', '16', '96', 'pass')]
    # This run has 64 intact records; no console insertion is removed.
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 43, (len(pairs), line)
        r = {k: ('' if v == 'none' else v) if k == 'remaining_hex' else int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 64 and [r['index'] for r in rows] == list(range(64))
    for r in rows:
        initial, final, progress, tail, hold, repeat = (r[k] for k in ('initial', 'final', 'progress', 'tail_bytes', 'hold_ms', 'repeat'))
        assert initial in (0, 1) and final in (0, 1) and progress in (0, 1) and tail in (1, 7) and hold in (3, 20) and repeat in (0, 1)
        assert r['index'] == initial*32+final*16+progress*8+(tail == 7)*4+(hold == 20)*2+repeat
        assert r['initial_mode'] == initial and r['changed_mode'] == final
        assert r['total_write'] == r['write_result'] == progress*4096+tail
        assert (r['parked_state'], r['parked_on_cpu'], r['parked_waiters']) == (1, 0, 1)
        assert r['before_slots'] == r['changed_slots'] == r['after_slots'] == 1
        assert r['before_bytes'] == r['changed_bytes'] == 4096
        assert r['before_flags'] == r['changed_flags'] == (8 if initial else 16)
        assert r['after_bytes'] == tail and r['after_flags'] == (8 if final else 16)
        assert r['empty_waiters'] == r['eof'] == 1 and r['errors'] == r['page_errors'] == 0
        assert r['page_bytes'] == 4096 and r['tail_first'] == ord('A')
        remaining = b'' if final or tail == 1 else b'BCDEFG'
        assert bytes.fromhex(r['remaining_hex']) == remaining
        assert r['remaining_read'] == (len(remaining) if remaining else -1)
        assert r['remaining_errno'] == (0 if remaining else 11)
        assert r['tail_missing'] == (6 if final and tail == 7 else 0)
        assert 0 < r['write_begin_ns'] <= r['parked_ns'] <= r['switch_begin_ns'] <= r['switch_end_ns'] <= r['changed_ns'] <= r['read_begin_ns'] <= r['write_end_ns']
        assert r['read_begin_ns'] <= r['read_end_ns']
        assert r['write_ns'] == r['write_end_ns']-r['write_begin_ns']
        assert r['switch_ns'] == r['switch_end_ns']-r['switch_begin_ns']
        r['mode_changed'] = int(initial != final)
        r['mixed_write'] = int(progress and initial != final)
        r['tail_received'] = 1+len(remaining)
        r['observed_park_ns'] = r['changed_ns']-r['parked_ns']
        r['resume_ns'] = r['write_end_ns']-r['read_begin_ns']
    totals = dict(cases=len(rows), mode_changes=sum(r['mode_changed'] for r in rows),
                  mixed_writes=sum(r['mixed_write'] for r in rows),
                  verified_page_bytes=sum(r['page_bytes'] for r in rows),
                  target_written_bytes=sum(r['write_result'] for r in rows),
                  tail_received=sum(r['tail_received'] for r in rows),
                  tail_missing=sum(r['tail_missing'] for r in rows),
                  eof_cases=sum(r['eof'] for r in rows))
    assert totals == dict(cases=64, mode_changes=32, mixed_writes=16, verified_page_bytes=262144,
                         target_written_bytes=131328, tail_received=160, tail_missing=96, eof_cases=64)
    fields = ['run', 'record']+list(rows[0])+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='client-result', total_cases=64, total_mixed_writes=16, total_tail_missing=96))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=64))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'64 native KVM cases and three result records; {a.out.stat().st_size} bytes')
    print(totals)
    for progress in (0, 1):
        for hold in (3, 20):
            selected = [r for r in rows if r['progress'] == progress and r['hold_ms'] == hold]
            print('progress', progress, 'hold_ms', hold, 'write_ns', min(r['write_ns'] for r in selected), max(r['write_ns'] for r in selected),
                  'park_ns', min(r['observed_park_ns'] for r in selected), max(r['observed_park_ns'] for r in selected),
                  'resume_ns', min(r['resume_ns'] for r in selected), max(r['resume_ns'] for r in selected))
    for changed in (0, 1):
        selected = [r for r in rows if r['mode_changed'] == changed]
        print('mode_changed', changed, 'fcntl_ns', min(r['switch_ns'] for r in selected), max(r['switch_ns'] for r in selected))


if __name__ == '__main__':
    main()
