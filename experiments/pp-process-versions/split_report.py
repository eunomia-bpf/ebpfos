#!/usr/bin/env python3
"""Report original Linux split callers racing shared-mm policy updates."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
from file_report import read, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('rebind_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    updates, callers, shared, outcomes = [], [], [], []
    for arm in ['native', 'compiled']:
        root = a.run / arm
        assert read(root, 'split-init.rc').strip() == '0'
        data = rows(root, 'rebind.csv')
        actual = [r for r in data if r[0] == 'split-update']
        assert len(actual) == 512
        workers = [r for r in data if r[0] == 'split-caller']
        assert len(workers) == 4
        assert {(int(r[1]), int(r[2])) for r in workers} == {(g, t) for g in range(2) for t in range(2)}
        for r in workers:
            group, thread, stable_deny, stable_allow, racing_deny, racing_allow, attempts, error = map(int, r[1:])
            assert [stable_deny, stable_allow] == [129-group, 128+group]
            assert attempts == 513 and racing_deny+racing_allow == 256 and error == 0
            callers.append(dict(arm=arm, group=group, thread=thread, stable_deny=stable_deny,
                                stable_allow=stable_allow, racing_deny=racing_deny, racing_allow=racing_allow,
                                policy_attempts=attempts, permission_restores=stable_allow+racing_allow, errors=error))
        for group, base in [(0, 36), (1, 34)]:
            before = base+2+4*group
            total, racing_deny_total, racing_allow_total = 0, 0, 0
            for round in range(256):
                r = next(r for r in actual if r[1:3] == [str(group), str(round)])
                g, ordinal, version, vmas_before, changed, after, deny, allow, checked, error = map(int, r[1:])
                assert g == group and ordinal == round and version == group^((round+1)&1)
                assert vmas_before == before and deny+allow == 2 and checked == 2 and error == 0
                assert before <= changed <= before+2*allow and (changed-before)%2 == 0
                assert after == before+2*(allow+2*version)
                updates.append(dict(arm=arm, group=group, update=round, version=version,
                                    vmas_before_racing_calls=before, changed_vma_bindings=changed,
                                    vmas_after_checks=after, racing_deny=deny, racing_allow=allow,
                                    racing_calls_using_old_view=allow if version == 0 else deny,
                                    racing_calls_using_new_view=deny if version == 0 else allow,
                                    completed_update_checks=checked, errors=error))
                total += changed
                racing_deny_total += deny
                racing_allow_total += allow
                before = after
            worker = next(r for r in data if r[:2] == ['split-worker', str(group)])
            assert list(map(int, worker[2:])) == [256, total, base, before, 0]
            selected = [r for r in callers if r['arm'] == arm and r['group'] == group]
            assert sum(r['racing_deny'] for r in selected) == racing_deny_total
            assert sum(r['racing_allow'] for r in selected) == racing_allow_total
            assert before == base+2+2*sum(r['permission_restores'] for r in selected)
            observed = next(r for r in data if r[:2] == ['split-shared', str(group)])
            assert list(map(int, observed[2:])) == [8388608, 2, 2, 4, 0]
            shared.append(dict(arm=arm, group=group, shared_bytes_checked=8388608,
                               groups_ready=2, groups_completed=2, shared_markers_checked=4, errors=0))
        selected = [r for r in updates if r['arm'] == arm]
        current = [r for r in callers if r['arm'] == arm]
        outcomes.append(dict(arm=arm, process_groups=2, caller_threads=4, updates=512,
                             changed_vma_bindings=sum(r['changed_vma_bindings'] for r in selected),
                             completed_update_policy_checks=sum(r['stable_deny']+r['stable_allow'] for r in current),
                             racing_policy_attempts=1024, policy_attempts=2052,
                             permission_restores=sum(r['permission_restores'] for r in current),
                             racing_calls_using_old_view=sum(r['racing_calls_using_old_view'] for r in selected),
                             racing_calls_using_new_view=sum(r['racing_calls_using_new_view'] for r in selected),
                             shared_alias_bytes_checked=16777216, errors=0))
    for name, data in [('split-updates', updates), ('split-callers', callers),
                       ('split-shared', shared), ('split-outcomes', outcomes)]:
        with (a.out / (name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (a.out / (name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
