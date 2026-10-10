#!/usr/bin/env python3
"""Extract signals to saved versus reloaded completion objects under KVM."""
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
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=(-?\d+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 39, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        method, initial, all_, delay, repeat = (r[k] for k in ('method', 'initial', 'all', 'timeout_ms', 'repeat'))
        assert method in range(3) and initial in (0, 1) and all_ in (0, 1)
        assert delay in (40, 100) and repeat in (0, 1)
        assert r['index'] == method * 16 + initial * 8 + all_ * 4 + (delay == 100) * 2 + repeat
        delivered = int(method != 1)
        assert r['timeout_jiffies'] > 0
        assert r['copied'] == r['first_try'] == initial and r['captured_old'] == 1
        assert r['target_old'] == int(method != 2) and r['target_active'] == delivered
        assert r['before_signal'] == (initial if method == 1 else 0)
        assert r['target_waiters'] == delivered
        assert (r['queued'], r['parked_state'], r['parked_on_cpu']) == (1, 2, 0)
        assert 0 <= r['remaining'] <= r['timeout_jiffies']
        assert bool(r['remaining']) == bool(delivered) and r['delivered'] == delivered and r['expired'] == 1 - delivered
        assert r['after_wait'] == (MAX if delivered and all_ else 0)
        assert r['post_try1'] == r['post_try2'] == int(delivered and all_)
        assert r['consumer_state'] == 0
        old_final = (MAX if all_ else initial + 1) if method == 1 else initial if method == 2 else MAX if all_ else 0
        assert r['old_final'] == old_final
        assert r['new_final'] == (MAX if method and delivered and all_ else 0)
        assert r['empty_old'] == r['empty_new'] == 1 and r['errors'] == 0
        assert 0 < r['transfer_begin_ns'] <= r['transfer_end_ns'] <= r['wait_begin_ns'] <= r['release_ns'] <= r['signal_begin_ns'] <= r['wait_end_ns']
        assert r['signal_begin_ns'] <= r['signal_end_ns']
        if not delivered:
            assert r['signal_end_ns'] < r['wait_end_ns']
        assert r['transfer_ns'] == r['transfer_end_ns'] - r['transfer_begin_ns']
        assert r['signal_ns'] == r['signal_end_ns'] - r['signal_begin_ns']
        assert r['wait_ns'] == r['wait_end_ns'] - r['wait_begin_ns']
        r['signal_to_return_ns'] = r['wait_end_ns'] - r['signal_begin_ns']
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=48 status=pass' in summaries[0]
    totals = dict(cases=48, copied_cases=sum(r['method'] != 0 for r in rows),
                  captured_old=sum(r['captured_old'] for r in rows), initial_consumed=sum(r['first_try'] for r in rows),
                  delivered=sum(r['delivered'] for r in rows), expired=sum(r['expired'] for r in rows),
                  stranded_signals=sum(not r['target_active'] and r['expired'] for r in rows),
                  persistent_followup_successes=sum(r['post_try1'] + r['post_try2'] for r in rows),
                  empty_cases=sum(r['empty_old'] and r['empty_new'] for r in rows))
    assert totals == dict(cases=48, copied_cases=32, captured_old=48, initial_consumed=24,
                          delivered=32, expired=16, stranded_signals=16,
                          persistent_followup_successes=32, empty_cases=48)
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['run', 'record'] + list(rows[0]) + ['total_' + k for k in totals], lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='module-result', total_cases=48))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_' + k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'48 KVM cases, module result and derived totals; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
