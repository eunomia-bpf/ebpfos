#!/usr/bin/env python3
"""Extract early native notifications, wait flags and timeout outcomes."""
import argparse
import csv
import gzip
from pathlib import Path
import re


def console(run):
    return gzip.decompress((run / 'console.log.gz').read_bytes()).decode()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--failed-run', type=Path, required=True)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    failed = console(a.failed_run)
    failures = re.findall(r'PX1_FAIL index=(\d+) error=(-?\d+)', failed)
    assert failures == [('0', '-22'), ('0', '-22')]
    assert 'PX1_EXIT=22' in failed and 'PX1_ROW ' not in failed and 'PX1_RESULT ' not in failed
    raw = console(a.run)
    assert 'PX1_EXIT=0' in raw
    assert not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    rows = []
    for line in raw.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=(-?\d+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 34, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 48 and [r['index'] for r in rows] == list(range(48))
    for r in rows:
        method, event, delay, repeat = (r[k] for k in ('method', 'event', 'timeout_ms', 'repeat'))
        assert method in range(3) and event in (0, 1) and delay in (20, 60) and repeat in range(4)
        assert r['index'] == method * 16 + event * 8 + (delay == 60) * 4 + repeat
        pending = int(event and method != 1)
        assert r['timeout_jiffies'] > 0
        assert (r['parked_state'], r['parked_on_cpu']) == (2, 0)
        assert r['before_flags'] == event * 2 and r['transferred_flags'] == pending * 2
        assert r['old_members'] == int(method == 0) and r['new_members'] == int(method != 0)
        assert r['same_callback'] == r['same_task'] == 1
        assert r['wake_result'] == r['new_calls'] == 0
        assert r['calls'] == r['old_calls'] == event
        assert r['callback_return'] == (0 if event else -1)
        assert r['target_state'] == (2 if event else 4294967295)
        assert r['remaining'] == pending * r['timeout_jiffies']
        assert r['pending_consumed'] == pending and r['expired'] == 1 - pending
        assert r['after_flags'] == r['after_state'] == 0
        assert r['empty_old'] == r['empty_new'] == 1
        assert r['old_self_linked'] == int(method != 0)
        assert 0 < r['migrate_begin_ns'] <= r['migrate_end_ns'] <= r['wait_begin_ns'] <= r['wait_end_ns']
        assert r['migrate_ns'] == r['migrate_end_ns'] - r['migrate_begin_ns']
        assert r['wait_ns'] == r['wait_end_ns'] - r['wait_begin_ns']
    summaries = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(summaries) == 1 and 'cases=48 status=pass' in summaries[0]
    totals = dict(cases=48, early_callbacks=sum(r['calls'] for r in rows),
                  pending_consumed=sum(r['pending_consumed'] for r in rows),
                  expired=sum(r['expired'] for r in rows),
                  dropped_pending=sum(r['event'] and r['method'] == 1 for r in rows),
                  no_event_controls=sum(not r['event'] for r in rows),
                  empty_queues=sum(r['empty_old'] and r['empty_new'] for r in rows))
    assert totals == dict(cases=48, early_callbacks=24, pending_consumed=16, expired=32,
                          dropped_pending=8, no_event_controls=24, empty_queues=48)
    fields = ['run', 'record'] + list(rows[0]) + ['error', 'exit', 'failure_markers'] + ['total_' + k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerow(dict(run=str(a.failed_run), record='failed-module', index=0,
                             error=-22, exit=22, failure_markers=len(failures), total_cases=0))
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='module-result', exit=0, total_cases=48))
        writer.writerow(dict(run=str(a.run), record='derived-totals', **{'total_' + k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'48 cases, module result, derived totals and failed-run record; {a.out.stat().st_size} bytes')
    print(totals)


if __name__ == '__main__':
    main()
