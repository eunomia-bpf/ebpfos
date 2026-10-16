#!/usr/bin/env python3
"""Report three-version process updates with unprivileged Linux split callers."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
from file_report import rows


def decision(version, kind):
    return -22 if version == 0 or (version == 2 and kind == 1) else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--standalone', action='store_true', help='extract only the concurrent workload, without prior regression tables')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if not a.standalone:
        subprocess.run([sys.executable, str(Path(__file__).with_name('delegated_report.py')),
                        '--run', str(a.run), '--out', str(a.out)], check=True)
    calls, callers, updates, outcomes = [], [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        observed = [r for r in data if r[0] == 'three-call']
        assert len(observed) == 776
        arm_calls = []
        for r in observed:
            group, thread, round_, racing, kind, old, new, result, passed = map(int, r[1:])
            assert group in [0, 1] and thread in [0, 1] and kind in [0, 1] and passed == 1
            assert 0 <= round_ <= 48 and racing in [0, 1]
            expected_new = (group+1+round_) % 3
            expected_old = (expected_new-1) % 3 if racing else expected_new
            assert new == expected_new and old == expected_old
            assert result in [decision(old, kind), decision(new, kind)]
            exclusive_old = int(racing and result == decision(old, kind) != decision(new, kind))
            exclusive_new = int(racing and result == decision(new, kind) != decision(old, kind))
            ambiguous = int(racing and decision(old, kind) == decision(new, kind))
            row = dict(arm=arm, group=group, thread=thread, update=round_, racing=racing,
                       argument='unaligned' if kind else 'aligned', old_version=old, new_version=new,
                       result=result, matches_only_old=exclusive_old, matches_only_new=exclusive_new,
                       matches_both=ambiguous, passed=1)
            calls.append(row)
            arm_calls.append(row)
        for group in range(2):
            phase = next(r for r in data if r[:3] == ['aligned-phase', str(group), '5'])
            base = int(phase[5])
            initial = [r for r in arm_calls if r['group'] == group and r['update'] == 0]
            assert len(initial) == 4 and all(not r['racing'] for r in initial)
            before = base+2+2*sum(r['result'] == 0 for r in initial)
            changed_total = 0
            for round_ in range(48):
                selected = [r for r in arm_calls if r['group'] == group and r['update'] == round_+1]
                assert len(selected) == 8
                assert {(r['thread'], r['racing'], r['argument']) for r in selected} == {
                    (t, racing, kind) for t in range(2) for racing in range(2) for kind in ['aligned', 'unaligned']}
                allowed = sum(r['result'] == 0 for r in selected)
                race_allowed = sum(r['racing'] and r['result'] == 0 for r in selected)
                actual = next(r for r in data if r[:3] == ['three-update', str(group), str(round_)])
                g, ordinal, version, prior, changed, after, success, checked, error = map(int, actual[1:])
                assert g == group and ordinal == round_ and version == (group+round_+2) % 3
                assert prior == before and success == allowed and checked == 4 and error == 0
                assert before <= changed <= before+2*race_allowed and (changed-before) % 2 == 0
                assert after == before+2*allowed
                updates.append(dict(arm=arm, group=group, update=round_, version=version,
                                    vmas_before_calls=before, changed_vma_bindings=changed,
                                    vmas_after_calls=after, successful_splits=allowed,
                                    settled_checks=4, racing_checks=4,
                                    matches_only_old=sum(r['matches_only_old'] for r in selected),
                                    matches_only_new=sum(r['matches_only_new'] for r in selected),
                                    matches_both=sum(r['matches_both'] for r in selected), errors=0))
                before = after
                changed_total += changed
            summary = next(r for r in data if r[:2] == ['three-summary', str(group)])
            assert list(map(int, summary[2:])) == [48, changed_total, base, before, 33554432, 0]
            for thread in range(2):
                selected = [r for r in arm_calls if r['group'] == group and r['thread'] == thread]
                assert len(selected) == 194
                stable = sum(not r['racing'] for r in selected)
                racing = sum(r['racing'] for r in selected)
                assert (stable, racing) == (98, 96)
                allowed = sum(r['result'] == 0 for r in selected)
                actual = next(r for r in data if r[:3] == ['three-caller', str(group), str(thread)])
                assert list(map(int, actual[3:])) == [stable, racing, 194, allowed, 0]
                callers.append(dict(arm=arm, group=group, thread=thread, settled_checks=stable,
                                    racing_checks=racing, policy_requests=194, permission_restores=allowed, errors=0))
        # Every completed epoch selects different versions in the two mms.
        for round_ in range(48):
            pair = [r for r in updates if r['arm'] == arm and r['update'] == round_]
            assert len(pair) == 2 and pair[0]['version'] != pair[1]['version']
        outcomes.append(dict(arm=arm, uid=1000, effective_caps=0, process_groups=2, caller_threads=4,
                             policy_versions=3, updates=96,
                             changed_vma_bindings=sum(r['changed_vma_bindings'] for r in updates if r['arm'] == arm),
                             policy_requests=776, settled_policy_checks=392, racing_policy_requests=384,
                             permission_restores=sum(r['result'] == 0 for r in arm_calls),
                             races_matching_only_old=sum(r['matches_only_old'] for r in arm_calls),
                             races_matching_only_new=sum(r['matches_only_new'] for r in arm_calls),
                             races_matching_both=sum(r['matches_both'] for r in arm_calls),
                             shared_alias_bytes_checked=67108864, errors=0))
    for name, records in [('three-calls', calls), ('three-callers', callers),
                          ('three-updates', updates), ('three-outcomes', outcomes)]:
        path = a.out/(name+'.csv')
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert path.stat().st_size <= 1000000


if __name__ == '__main__':
    main()
