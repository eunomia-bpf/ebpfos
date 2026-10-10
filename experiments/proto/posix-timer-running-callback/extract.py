#!/usr/bin/env python3
"""Extract all callback lifetime observations, without altering the raw log."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import statistics

p = argparse.ArgumentParser()
p.add_argument('raw_dir', type=Path)
p.add_argument('--csv', required=True, type=Path)
args = p.parse_args()
raw = gzip.decompress((args.raw_dir/'console.log.gz').read_bytes()).decode(errors='replace')
assert 'PX1_EXIT=0' in raw and 'PX1_FAILURE' not in raw
assert not any(s in raw for s in ('WARNING:', 'Oops:', 'kernel BUG'))
# Inspected first-run printk insertion in record 0. Unknown splits fail below.
notice = '[    1.266712] probe (73) used greatest stack depth: 13568 bytes left\r\n'
assert raw.count(notice) <= 1
view = raw.replace(notice, '')
fields = ('index policy old_tid new_tid initial_blocked done_after_action '
          'blocked_after_action blocked_after_hold old_before_version old_after_version '
          'old_before_tag old_after_tag old_entry_default old_exit_default '
          'new_before_version new_after_version new_before_tag new_after_tag '
          'overlap_blocked new_complete_before_old action_ns held_after_action_ns '
          'exit_after_action_ns release_to_finish_ns release_to_exit_ns new_setup_ns '
          'new_exit_after_action_ns old_thread_gone new_thread_gone error').split()
rows = []
for line in view.splitlines():
    if line.startswith('PX1_THREAD '):
        pairs = re.findall(r'(\w+)=(-?\d+)', line)
        row = {k: int(v) for k, v in pairs}
        assert len(pairs) == len(fields) and set(row) == set(fields), line
        rows.append(row)
assert len(rows) == view.count('PX1_THREAD ') == 32
for i, row in enumerate(rows):
    policy = i//8
    assert row['index'] == i and row['policy'] == policy
    assert row['initial_blocked'] == row['old_thread_gone'] == 1
    assert row['old_before_version'] == row['old_after_version'] == 1
    assert row['old_before_tag'] == row['old_after_tag'] == 0x12340000+i
    assert row['old_entry_default'] == 1 and row['old_exit_default'] == (2 if policy == 3 else 1)
    assert row['done_after_action'] == int(policy == 0)
    assert row['blocked_after_action'] == row['blocked_after_hold'] == int(policy != 0)
    assert row['overlap_blocked'] == row['new_complete_before_old'] == int(policy == 3)
    assert row['new_thread_gone'] == int(policy == 3) and row['error'] == 0
    if policy == 3:
        assert row['new_before_version'] == row['new_after_version'] == 2
        assert row['new_before_tag'] == row['new_after_tag'] == 0x23450000+i
        assert row['old_tid'] != row['new_tid'] and row['new_tid'] > 0
        assert 0 < row['new_exit_after_action_ns'] < row['held_after_action_ns']
    else:
        for key in ('new_tid', 'new_before_version', 'new_after_version',
                    'new_before_tag', 'new_after_tag', 'new_setup_ns', 'new_exit_after_action_ns'):
            assert row[key] == 0
    if policy:
        assert 5000000 <= row['held_after_action_ns'] < row['exit_after_action_ns']
        assert 0 < row['release_to_finish_ns'] <= row['release_to_exit_ns']
    else:
        for key in ('held_after_action_ns', 'exit_after_action_ns',
                    'release_to_finish_ns', 'release_to_exit_ns'):
            assert row[key] == 0
assert view.count('PX1_RESULT ') == 1
assert 'PX1_RESULT cases=32 entries=40 completions=40 timers_deleted=40 error=0' in view
with args.csv.open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert args.csv.stat().st_size <= 1000000
def stats(values):
    return dict(n=len(values), min_ns=min(values), median_ns=statistics.median(values), max_ns=max(values))
groups = {}
for policy in range(4):
    group = [r for r in rows if r['policy'] == policy]
    groups[policy] = dict(cases=len(group), action=stats([r['action_ns'] for r in group]),
                         blocked_after_action=sum(r['blocked_after_action'] for r in group),
                         blocked_after_hold=sum(r['blocked_after_hold'] for r in group))
    if policy:
        for key in ('held_after_action_ns', 'exit_after_action_ns', 'release_to_finish_ns', 'release_to_exit_ns'):
            groups[policy][key] = stats([r[key] for r in group])
    if policy == 3:
        for key in ('new_setup_ns', 'new_exit_after_action_ns'):
            groups[policy][key] = stats([r[key] for r in group])
report = dict(cases=32, entries=40, completions=40, timers_deleted=40,
              csv_bytes=args.csv.stat().st_size, by_policy=groups,
              parsing_repairs=[notice] if notice in raw else [],
              guest_identity=[line for line in raw.splitlines() if 'Linux version ' in line or line.startswith('Linux (none)')],
              runtime=[line for line in raw.splitlines() if line.startswith('PX1_RUNTIME ')],
              clock_notices=[line for line in raw.splitlines() if 'clocksource:' in line and
                             any(s in line for s in ('unstable', 'Switched', 'watchdog'))])
(args.raw_dir/'analysis.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
