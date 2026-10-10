#!/usr/bin/env python3
"""Extract separate parent and descendant joins from retained KVM output."""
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
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode().replace('\r\n', '\n')
    assert 'PX1_EXIT=0' in raw and 'PX1_CLIENT cases=64 status=pass' in raw
    assert not any(x in raw for x in ('WARNING:', 'Oops:', 'kernel BUG', 'PX1_FAIL'))
    # Exactly observed kernel notices split case 14 and case 26. Remove only
    # those inserted fragments in this parsing view; raw stays unchanged.
    notices = (
        '[    3.240930] clocksource: Watchdog remote CPU 3 read timed out\n',
        '[    4.240755] clocksource: Marking clocksource tsc unstable due to inter CPU skew\n',
        '[    4.243182] clocksource: CPU1      15090154192 < CPU0      15090154918 (cycles)\n',
        '[    4.245753] tsc: Marking TSC unstable due to clocksource watchdog\n',
    )
    parsed = raw
    for message in notices:
        assert parsed.count(message) == 1
        parsed = parsed.replace(message, '')
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        pairs = re.findall(r'(\w+)=(\d+)', line.split('PX1_ROW ', 1)[1])
        assert len(pairs) == 132, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 64 and [r['index'] for r in rows] == list(range(64))
    assert len({(r['mode'], r['parent_api'], r['api'], r['hold_ms'], r['repeat']) for r in rows}) == 64
    for r in rows:
        m, pa, ca, hold = (r[k] for k in ('mode', 'parent_api', 'api', 'hold_ms'))
        assert m in (0, 1) and pa in (0, 1) and ca in (0, 1) and hold in (3, 20) and r['repeat'] < 4
        executed = int(bool(m or not ca))
        for phase in ('held', 'middle', 'done'):
            v = lambda k: r[phase+'_'+k]
            assert v('released') == v('parent_entries') == v('parent_queued') == 1
            assert v('drop_release_seen') == v('drop_entries_seen') == 0
            assert v('parent_callback_stored') == v('child_callback_stored') == 1
            assert v('refs') == (1 if phase == 'done' else 2 if m else 3)
            assert v('blocker_owned') == v('blocker_active') == (0 if phase == 'done' else 1-m)
            assert v('blocker_completed') == (1-m if phase == 'done' else 0)
        for k in ('completed', 'pending', 'end_ns'):
            assert r['held_parent_'+k] == 0
        assert r['held_parent_owned'] == r['held_parent_active'] == 1 and r['held_parent_busy'] == 2
        for k in ('entries', 'completed', 'owned', 'active', 'pending', 'busy', 'queued', 'entry_ns', 'end_ns'):
            assert r['held_child_'+k] == 0
        assert r['held_parent_joined'] == r['held_child_joined'] == r['held_wakes'] == 0
        for phase in ('middle', 'done'):
            assert r[phase+'_parent_joined'] == r[phase+'_parent_completed'] == 1
            for k in ('active', 'pending', 'busy', 'owned'):
                assert r[phase+'_parent_'+k] == 0
            if pa:
                assert r[phase+'_parent_join_rc'] == 0  # Queue flush has no return value.
            else:
                assert r[phase+'_parent_join_rc'] in (0, 1)
            assert r[phase+'_child_queued'] == 1
        assert r['middle_child_joined'] == r['middle_wakes'] == r['middle_child_completed'] == 0
        assert r['middle_child_owned'] == 1
        assert r['middle_child_entries'] == r['middle_child_active'] == m
        assert r['middle_child_pending'] == 1-m and r['middle_child_busy'] == (2 if m else 1)
        assert r['done_child_joined'] == 1
        assert r['done_child_entries'] == r['done_child_completed'] == r['done_wakes'] == executed
        for k in ('active', 'pending', 'busy', 'owned'):
            assert r['done_child_'+k] == 0
        assert r['done_child_join_rc'] == (1-m if ca else 1)
        t = lambda k: r['done_'+k]
        assert 0 < t('drop_begin_ns') <= t('drop_end_ns') <= t('release_begin_ns') <= t('release_end_ns') <= t('parent_join_begin_ns') <= t('parent_end_ns') <= t('parent_join_end_ns') <= t('child_join_begin_ns') <= t('child_join_end_ns')
        assert t('release_begin_ns') <= t('parent_entry_ns') <= t('parent_join_begin_ns')
        if m:
            assert t('parent_join_begin_ns') <= t('child_entry_ns') <= t('parent_end_ns')
        if executed:
            assert t('child_join_begin_ns') < t('wake_ns') <= t('child_end_ns') <= t('child_join_end_ns')
            if not m:
                assert t('wake_ns') <= t('child_entry_ns') <= t('child_end_ns')
        else:
            assert t('child_entry_ns') == t('child_end_ns') == t('wake_ns') == 0
        r['fput_body_ns'] = t('drop_end_ns')-t('drop_begin_ns')
        r['release_body_ns'] = t('release_end_ns')-t('release_begin_ns')
        r['parent_drain_ns'] = t('parent_join_end_ns')-t('parent_join_begin_ns')
        r['child_drain_ns'] = t('child_join_end_ns')-t('child_join_begin_ns')
        r['between_drains_ns'] = t('child_join_begin_ns')-t('parent_join_end_ns')
        r['wake_after_child_join_ns'] = t('wake_ns')-t('child_join_begin_ns') if executed else 0
    results = [line for line in raw.splitlines() if 'PX1_RESULT ' in line]
    assert len(results) == 1
    totals = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', results[0].split('PX1_RESULT ', 1)[1])}
    assert totals == dict(created=64, freed=64, files=64, releases=64, parent_queued=64,
                          child_queued=64, parent_entries=64, child_entries=48, parent_completed=64,
                          child_completed=48, parent_acquired=64, child_acquired=64, parent_returned=64,
                          child_returned=64, blocker_entries=32, blocker_completed=32, wakes=48,
                          parent_joins=64, child_joins=64, live=0), totals
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['run', 'record']+list(rows[0])+['total_'+k for k in totals], lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', **r))
        writer.writerow(dict(run=str(a.run), record='module-totals', **{'total_'+k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'{len(rows)} KVM cases plus totals; {a.out.stat().st_size} CSV bytes')


if __name__ == '__main__':
    main()
