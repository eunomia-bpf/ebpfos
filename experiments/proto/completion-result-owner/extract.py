#!/usr/bin/env python3
"""Extract delivered completion events and the result object each consumer reads."""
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
        assert len(pairs) == 50, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        method, seed, failed, all_, repeat = (r[k] for k in ('method', 'seed', 'failed', 'all', 'repeat'))
        assert method in range(3) and seed in (0, 1) and failed in (0, 1) and all_ in (0, 1) and repeat in (0, 1)
        assert r['index'] == method * 16 + seed * 8 + failed * 4 + all_ * 2 + repeat
        initial = 4294967301 if seed else 11
        outcome = -5 if failed else 0
        stale = int(method == 1)
        assert r['initial_value'] == initial and r['expected_value'] == initial + 7
        assert r['expected_sequence'] == 24 and r['expected_status'] == outcome
        assert r['captured_old'] == 1 and r['write_old'] == int(method != 2)
        assert r['signal_old'] == int(method == 0) and r['same_owner'] == 1 - stale
        assert (r['target_waiters'], r['queued'], r['parked_state'], r['parked_on_cpu']) == (1, 1, 2, 0)
        assert 0 < r['remaining'] <= r['timeout_jiffies'] and r['delivered'] == 1
        assert r['stale'] == stale
        assert r['observed_value'] == (initial if stale else initial + 7)
        assert r['observed_sequence'] == (23 if stale else 24)
        assert r['observed_status'] == (-115 if stale else outcome)
        assert r['observed_old_value'] == (initial if method == 2 else initial + 7)
        assert r['observed_old_sequence'] == (23 if method == 2 else 24)
        assert r['observed_old_status'] == (-115 if method == 2 else outcome)
        assert r['post_try1'] == r['post_try2'] == all_ and r['consumer_state'] == 0
        assert r['old_done'] == (MAX if method == 0 and all_ else 0)
        assert r['new_done'] == (MAX if method and all_ else 0)
        assert r['empty_old'] == r['empty_new'] == 1 and r['errors'] == 0
        assert 0 < r['transfer_begin_ns'] <= r['transfer_end_ns'] <= r['wait_begin_ns'] <= r['release_ns'] <= r['write_begin_ns'] <= r['write_end_ns'] <= r['signal_begin_ns'] <= r['wait_end_ns'] <= r['read_end_ns']
        assert r['signal_begin_ns'] <= r['signal_end_ns']
        assert r['transfer_ns'] == r['transfer_end_ns'] - r['transfer_begin_ns']
        assert r['write_ns'] == r['write_end_ns'] - r['write_begin_ns']
        assert r['signal_ns'] == r['signal_end_ns'] - r['signal_begin_ns']
        assert r['wait_ns'] == r['wait_end_ns'] - r['wait_begin_ns']
        r['signal_to_read_ns'] = r['read_end_ns'] - r['signal_begin_ns']
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=48 status=pass' in summaries[0]
    totals = dict(cases=48, delivered=sum(r['delivered'] for r in rows), stale=sum(r['stale'] for r in rows),
                  fresh=sum(not r['stale'] for r in rows),
                  stale_values=sum(r['observed_value'] != r['expected_value'] for r in rows),
                  stale_sequences=sum(r['observed_sequence'] != r['expected_sequence'] for r in rows),
                  stale_statuses=sum(r['observed_status'] != r['expected_status'] for r in rows),
                  followup_successes=sum(r['post_try1'] + r['post_try2'] for r in rows),
                  empty_cases=sum(r['empty_old'] and r['empty_new'] for r in rows))
    assert totals == dict(cases=48, delivered=48, stale=16, fresh=32, stale_values=16,
                          stale_sequences=16, stale_statuses=16, followup_successes=48, empty_cases=48)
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
