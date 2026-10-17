#!/usr/bin/env python3
"""Extract actual build failure and KVM observations; assert fixture obligations."""
import argparse
import csv
import gzip
from pathlib import Path
import re


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--failed', type=Path, required=True)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    failure = gzip.decompress((a.failed/'build.log.gz').read_bytes()).decode()
    assert 'no_llseek' in failure and 'undeclared' in failure
    assert not (a.failed/'console.log.gz').exists()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode().replace('\r\n', '\n')
    assert 'PX1_EXIT=0' in raw and 'PX1_CLIENT cases=64 status=pass' in raw
    assert not any(x in raw for x in ('WARNING:', 'Oops:', 'kernel BUG', 'PX1_FAIL'))
    # Two observed printk insertions split fields in the serial stream. Join
    # only these exact messages in the parsing view; preserve raw unchanged.
    insertions = (
        '[    3.861816] clocksource: Watchdog remote CPU 3 read timed out\n',
        '[    5.558794] PX1_RESULT created=64 freed=64 files=64 releases=64 queued=64 entries=48 completed=48 blocker_entries=32 blocker_completed=32 ref_gets=64 ref_puts=64 wakes=48 joins=64 live=0\n',
    )
    parsed = raw
    for message in insertions:
        assert parsed.count(message) == 1
        parsed = parsed.replace(message, '')
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW ' not in line:
            continue
        line = line.split('PX1_ROW ', 1)[1]
        pairs = re.findall(r'(\w+)=(\d+)', line)
        assert len(pairs) == 88, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 64
    assert [r['index'] for r in rows] == list(range(64))
    assert len({(r['mode'], r['api'], r['hold_ms'], r['repeat']) for r in rows}) == 64
    for r in rows:
        m, c, delay = r['mode'], r['api'], r['hold_ms']
        assert m in (0, 1) and c in (0, 1) and delay in (3, 20) and r['repeat'] < 8
        executed = int(bool(m or not c))
        assert r['initial_refs'] == (2 if m else 3)
        assert r['initial_released'] == r['initial_work_ref'] == r['initial_entries'] == 0
        assert r['initial_blocker_ref'] == r['initial_blocker_active'] == 1-m
        for prefix in ('held', 'done'):
            assert r[prefix+'_released'] == r[prefix+'_queued'] == r[prefix+'_callback_stored'] == 1
            assert r[prefix+'_drop_release_seen'] == r[prefix+'_drop_entries_seen'] == 0
        assert r['held_refs'] == (2 if m else 3)
        assert r['held_work_ref'] == 1
        assert r['held_active'] == r['held_entries'] == m
        assert r['held_pending'] == 1-m and r['held_busy'] == (2 if m else 1)
        assert r['held_completed'] == r['held_joined'] == 0
        assert r['held_blocker_ref'] == r['held_blocker_active'] == 1-m
        assert r['done_refs'] == r['done_joined'] == 1
        for k in ('work_ref', 'blocker_ref', 'active', 'pending', 'busy', 'blocker_active'):
            assert r['done_'+k] == 0
        assert r['done_entries'] == r['done_completed'] == r['done_wakes'] == executed
        assert r['done_blocker_completed'] == 1-m
        assert r['done_join_rc'] == (1-m if c else 1)
        t = lambda k: r['done_'+k]
        assert 0 < t('drop_begin_ns') <= t('drop_end_ns') <= t('release_begin_ns') <= t('release_end_ns') <= t('join_begin_ns') <= t('join_end_ns')
        if executed:
            assert t('join_begin_ns') < t('wake_ns') <= t('work_end_ns') <= t('join_end_ns')
            assert t('release_begin_ns') <= t('entry_ns') <= t('work_end_ns')
        else:
            assert t('entry_ns') == t('work_end_ns') == t('wake_ns') == 0
        r['fput_body_ns'] = t('drop_end_ns')-t('drop_begin_ns')
        r['release_body_ns'] = t('release_end_ns')-t('release_begin_ns')
        r['join_body_ns'] = t('join_end_ns')-t('join_begin_ns')
        r['release_to_join_ns'] = t('join_begin_ns')-t('release_end_ns')
        r['wake_after_join_ns'] = t('wake_ns')-t('join_begin_ns') if executed else 0
    result_lines = [x for x in raw.splitlines() if 'PX1_RESULT ' in x]
    assert len(result_lines) == 1
    totals = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', result_lines[0].split('PX1_RESULT ', 1)[1])}
    assert totals == dict(created=64, freed=64, files=64, releases=64, queued=64,
                          entries=48, completed=48, blocker_entries=32, blocker_completed=32,
                          ref_gets=64, ref_puts=64, wakes=48, joins=64, live=0), totals
    fields = ['run', 'record', 'build_no_llseek_error', 'kvm_executed']+list(rows[0])
    fields += ['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerow(dict(run=str(a.failed), record='build-failure', build_no_llseek_error=1, kvm_executed=0))
        for r in rows:
            writer.writerow(dict(run=str(a.run), record='case', build_no_llseek_error=0, kvm_executed=1, **r))
        writer.writerow(dict(run=str(a.run), record='module-totals', build_no_llseek_error=0,
                             kvm_executed=1, **{'total_'+k: v for k, v in totals.items()}))
    assert a.out.stat().st_size <= 1_000_000
    print(f'{len(rows)} KVM cases, build failure, module totals; {a.out.stat().st_size} bytes')


if __name__ == '__main__':
    main()
