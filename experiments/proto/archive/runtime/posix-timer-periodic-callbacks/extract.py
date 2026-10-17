#!/usr/bin/env python3
"""Extract all case and invocation records; no raw output is rewritten."""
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
p.add_argument('--callbacks-csv', required=True, type=Path)
args = p.parse_args()
raw = gzip.decompress((args.raw_dir/'console.log.gz').read_bytes()).decode(errors='replace')
assert 'PX1_EXIT=0' in raw and 'PX1_FAILURE' not in raw
assert not any(s in raw for s in ('WARNING:', 'Oops:', 'kernel BUG'))
case_fields = ('index policy target initial_count action_count held_count final_count completed retained '
               'blocked_after_action blocked_after_hold remaining_after_one entered_after_action '
               'setup_ns action_ns hold_ns first_release_to_exit_ns release_to_last_exit_ns '
               'action_to_last_exit_ns error').split()
callback_fields = ('index slot tid before_version after_version before_tag after_tag entered_after_action '
                   'done thread_gone entry_after_action_ns finish_after_action_ns exit_after_action_ns').split()
def records(prefix, fields):
    rows = []
    for line in raw.splitlines():
        if line.startswith(prefix):
            pairs = re.findall(r'(\w+)=(-?\d+)', line)
            row = {k: int(v) for k, v in pairs}
            assert len(pairs) == len(fields) and set(row) == set(fields), line
            rows.append(row)
    assert len(rows) == raw.count(prefix)
    return rows
cases = records('PX1_PERIODIC ', case_fields)
callbacks = records('PX1_CALLBACK ', callback_fields)
assert len(cases) == 24
assert len(callbacks) == sum(row['final_count'] for row in cases)
for index, row in enumerate(cases):
    policy = index//6
    assert row['index'] == index and row['policy'] == policy
    assert row['target'] == (3 if policy else 1)
    assert row['target'] <= row['initial_count'] <= row['action_count'] <= row['held_count'] <= row['final_count'] <= 64
    assert row['blocked_after_action'] == row['action_count']
    assert row['blocked_after_hold'] == row['held_count']
    assert row['completed'] == row['retained'] == row['final_count'] and row['error'] == 0
    assert row['hold_ns'] >= 5000000
    assert row['action_to_last_exit_ns'] >= row['hold_ns']
    if policy == 3:
        assert row['remaining_after_one'] >= 2 and row['first_release_to_exit_ns'] > 0
    else:
        assert row['remaining_after_one'] == row['first_release_to_exit_ns'] == 0
    group = [c for c in callbacks if c['index'] == index]
    assert len(group) == row['final_count']
    assert [c['slot'] for c in group] == list(range(row['final_count']))
    assert len({c['tid'] for c in group[:row['held_count']]}) == row['held_count']
    assert row['entered_after_action'] == sum(c['entered_after_action'] for c in group)
    assert row['action_to_last_exit_ns'] == max(c['exit_after_action_ns'] for c in group)
    for c in group:
        assert c['before_version'] == c['after_version'] == c['done'] == c['thread_gone'] == 1
        assert c['before_tag'] == c['after_tag'] == 0x12340000+index
        assert c['entered_after_action'] == int(c['entry_after_action_ns'] > 0)
        assert 0 < c['finish_after_action_ns'] <= c['exit_after_action_ns']
result = records('PX1_RESULT ', ['cases', 'entries', 'completions', 'timers_deleted', 'error'])
assert result == [dict(cases=24, entries=len(callbacks), completions=len(callbacks), timers_deleted=24, error=0)]
for path, fields, rows in [(args.csv, case_fields, cases), (args.callbacks_csv, callback_fields, callbacks)]:
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert path.stat().st_size <= 1000000
def stats(values):
    return dict(n=len(values), min_ns=min(values), median_ns=statistics.median(values), max_ns=max(values))
groups = {}
for policy in range(4):
    group = [r for r in cases if r['policy'] == policy]
    groups[policy] = dict(cases=len(group), entries=sum(r['final_count'] for r in group),
                         counts=[r['final_count'] for r in group],
                         entered_after_action=sum(r['entered_after_action'] for r in group),
                         remaining_after_one=[r['remaining_after_one'] for r in group])
    for field in ('setup_ns', 'action_ns', 'hold_ns', 'release_to_last_exit_ns', 'action_to_last_exit_ns'):
        groups[policy][field] = stats([r[field] for r in group])
    if policy == 3:
        groups[policy]['first_release_to_exit_ns'] = stats([r['first_release_to_exit_ns'] for r in group])
report = dict(result=result[0], by_policy=groups, parsing_repairs=[],
              csv_bytes=args.csv.stat().st_size, callback_csv_bytes=args.callbacks_csv.stat().st_size,
              guest_identity=[line for line in raw.splitlines() if 'Linux version ' in line or line.startswith('Linux (none)')],
              runtime=[line for line in raw.splitlines() if line.startswith('PX1_RUNTIME ')],
              clock_notices=[line for line in raw.splitlines() if 'clocksource:' in line and
                             any(s in line for s in ('Switched', 'unstable', 'watchdog'))])
(args.raw_dir/'analysis.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
