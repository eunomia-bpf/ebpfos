#!/usr/bin/env python3
"""Extract this small native probe's records; retain raw serial output unchanged."""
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
assert 'PX1_FAILURE' not in raw and 'PX1_EXIT=0' in raw
assert not any(s in raw for s in ('WARNING:', 'Oops:', 'kernel BUG'))
# These exact, inspected printk insertions split records 4 and 33 in the first run.
# Unknown insertions remain visible and cause an incomplete-record failure.
notices = [
    '[    2.032180] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r\n',
    '[    2.366183] ACPI: PM: Preparing to enter system sleep state S5\r\n',
    '[    2.368904] reboot: Power down\r\n',
]
view = raw
repairs = []
for notice in notices:
    if notice in view:
        assert view.count(notice) == 1
        view = view.replace(notice, '')
        repairs.append(notice)
fields = ('index policy signal old_tag new_tag pending_before ready_before '
          'pending_after_action ready_after_action old_delivered new_delivered '
          'first_tag first_code first_error action_ns new_setup_ns read_ns '
          'reference_read_ns reference_delivered timers_deleted live_timers '
          'live_fds pending_after_drain ready_after_drain error').split()
rows = []
for line in view.splitlines():
    if line.startswith('PX1_POSIX '):
        pairs = re.findall(r'(\w+)=(-?\d+)', line)
        row = {k: int(v) for k, v in pairs}
        assert len(pairs) == len(fields) and set(row) == set(fields), line
        rows.append(row)
assert len(rows) == view.count('PX1_POSIX ') == 36
for i, row in enumerate(rows):
    policy = i//6
    assert row['index'] == i and row['policy'] == policy
    assert row['old_tag'] == 0x12340000+i and row['new_tag'] == 0x23450000+i
    assert row['old_delivered'] in (0, 1)
    if policy == 0:
        assert row['old_delivered'] == 1
    assert row['new_delivered'] == int(policy >= 4)
    assert row['timers_deleted'] == (3 if policy == 5 else 2)
    for key in ('pending_before', 'ready_before', 'reference_delivered'):
        assert row[key] == 1
    for key in ('live_timers', 'live_fds', 'pending_after_drain', 'ready_after_drain', 'error'):
        assert row[key] == 0
assert view.count('PX1_RESULT ') == 1
assert 'PX1_RESULT cases=36 expected_cases=36 timers_deleted=78 live_timers=0 live_fds=0 error=0' in view
with args.csv.open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert args.csv.stat().st_size <= 1000000
def stats(values):
    return dict(n=len(values), min_ns=min(values), median_ns=statistics.median(values), max_ns=max(values))
groups = {}
for policy in range(6):
    group = [r for r in rows if r['policy'] == policy]
    groups[policy] = dict(cases=len(group), old_delivered=sum(r['old_delivered'] for r in group),
                          new_delivered=sum(r['new_delivered'] for r in group),
                          pending_after_action=sum(r['pending_after_action'] for r in group),
                          ready_after_action=sum(r['ready_after_action'] for r in group),
                          read=stats([r['read_ns'] for r in group]))
    if policy:
        groups[policy]['action'] = stats([r['action_ns'] for r in group])
    if policy >= 4:
        groups[policy]['new_setup'] = stats([r['new_setup_ns'] for r in group])
analysis = dict(raw='console.log.gz', csv=str(args.csv), cases=36, timers_deleted=78,
                parsing_repairs=repairs, by_policy=groups,
                reference_read=stats([r['reference_read_ns'] for r in rows]),
                guest_identity=[s for s in raw.splitlines() if 'Linux version ' in s or s.startswith('Linux (none)')],
                clock_notices=[s for s in raw.splitlines() if 'clocksource:' in s and
                               any(x in s for x in ('unstable', 'Switched', 'watchdog'))])
(args.raw_dir/'analysis.json').write_text(json.dumps(analysis, indent=2)+'\n')
print(json.dumps(analysis, indent=2))
