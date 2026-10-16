#!/usr/bin/env python3
"""Extract shared-file-table counterexamples and isolated process entry."""
import argparse
import csv
from pathlib import Path
import statistics
import subprocess
import sys
from file_report import rows
from field_report import decision


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('fork_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    files, identities, policies, samples, costs, outcomes, programs = [], [], [], [], [], [], []
    for arm in ['native', 'compiled']:
        records = rows(a.run/arm, 'aligned.csv')
        tagged = {name: [r for r in records if r[0] == 'launch-'+name]
                  for name in ['files', 'identity', 'fd', 'policy', 'cost', 'worker', 'spawn', 'summary', 'loaded']}
        assert {n: len(tagged[n]) for n in ['files', 'identity', 'fd', 'policy', 'cost', 'worker', 'spawn']} == dict(
            files=12, identity=18, fd=18, policy=72, cost=1920, worker=18, spawn=18)
        assert tagged['summary'] == [['launch-summary', arm, '18', '72', '0']]
        all_ids = set()
        for mode in range(2):
            mismatches = refused = calls = shared_checks = cow_checks = 0
            for test in range(6):
                groups = range(2) if test < 3 else range(1)
                for group in groups:
                    key = list(map(str, [mode, test, group]))
                    desired = (test+group) % 3
                    effective = (test+1) % 3 if not mode and test < 3 else desired
                    missing = int(not mode and test >= 3)

                    def selected(name):
                        return [r for r in tagged[name] if r[1:4] == key]

                    identity, = selected('identity')
                    assert list(map(int, identity[4:7])) == [desired, effective, missing]
                    assert identity[7] == identity[9] and identity[10:] == ['1000', '1000', '0']
                    assert identity[7] not in all_ids
                    all_ids.add(identity[7])
                    spawn, = selected('spawn')
                    assert spawn[4:] == [identity[7], str(int(test < 3))]
                    worker, = selected('worker')
                    assert worker[4:] == [identity[7], '0']
                    descriptor, = selected('fd')
                    assert list(map(int, descriptor[4:])) == [1-missing, -1 if missing else 0]
                    identities.append(dict(arm=arm, mode=mode, test=test, group=group, requested_version=desired,
                                           inherited_effective_version=effective, selected_fd_present=1-missing,
                                           pid=identity[7], parent_pid=identity[8], process_group=identity[9], uid=1000, effective_caps=0))
                    if test < 3:
                        observation, = selected('files')
                        assert list(map(int, observation[4:])) == [mode, 100+10*test+group, 1]
                        files.append(dict(arm=arm, mode=mode, test=test, group=group,
                                          parent_cloexec_after_child_selection=mode,
                                          shared_open_file_position=100+10*test+group, passed=1))
                    observed = selected('policy')
                    assert len(observed) == 4
                    for shared in range(2):
                        for kind in range(2):
                            r, = [r for r in observed if r[7:9] == list(map(str, [shared, kind]))]
                            assert list(map(int, r[4:7])) == [desired, effective, missing]
                            address = int(r[9])
                            assert address % 65536 == (0 if kind else 4096)
                            actual = 0 if missing else decision(effective, shared, address)
                            assert list(map(int, r[10:])) == [9 if missing else 0, 1-missing, actual, 1-missing, 1]
                            mismatch = int(not missing and actual != decision(desired, shared, address))
                            mismatches += mismatch
                            refused += missing
                            shared_checks += int(not missing and shared)
                            cow_checks += int(not missing and not shared)
                            policies.append(dict(arm=arm, mode=mode, test=test, group=group, requested_version=desired,
                                                 inherited_effective_version=effective, shared=shared, aligned=kind,
                                                 binding_error=9 if missing else 0, syscall_executed=1-missing,
                                                 result=actual, requested_result_mismatch=mismatch, data_passed=1-missing))
                            windows = [r for r in selected('cost') if r[6:8] == list(map(str, [shared, kind]))]
                            assert len(windows) == (0 if missing else 32)
                            if windows:
                                assert {int(r[8]) for r in windows} == set(range(32))
                            for sample in windows:
                                assert list(map(int, sample[4:6])) == [desired, effective]
                                assert int(sample[9]) == address and int(sample[10]) == 1024
                                assert int(sample[12]) == 1024*actual and int(sample[13]) > 0
                                samples.append(dict(arm=arm, mode=mode, test=test, group=group, version=effective,
                                                    shared=shared, aligned=kind, window=int(sample[8]), calls=1024,
                                                    cycles=int(sample[11]), tsc_khz=int(sample[13]),
                                                    ns_per_call=int(sample[11])*1e6/1024/int(sample[13])))
                                calls += 1024
            assert (mismatches, refused, calls, shared_checks, cow_checks) == (
                (8, 12, 786432, 12, 12) if not mode else (0, 0, 1179648, 18, 18))
            outcomes.append(dict(arm=arm, mode=mode, exec_process_groups=9, paired_rounds=3, policy_versions=3,
                                 actual_policy_requests=24 if not mode else 36, requested_result_mismatches=mismatches,
                                 closed_selection_refusals=refused, shared_alias_checks=shared_checks,
                                 private_cow_checks=cow_checks, timed_calls=calls, test_errors=0))
            for version in range(3):
                for shared in range(2):
                    for kind in range(2):
                        values = sorted(s['ns_per_call'] for s in samples if
                                        (s['arm'], s['mode'], s['version'], s['shared'], s['aligned']) == (arm, mode, version, shared, kind))
                        assert len(values) == (64 if not mode else 96)
                        costs.append(dict(arm=arm, mode=mode, version=version, shared=shared, aligned=kind,
                                          windows=len(values), calls_per_window=1024, median_ns_per_call=statistics.median(values),
                                          max_window_ns_per_call=max(values)))
        if arm == 'compiled':
            assert len(tagged['loaded']) == 3
            for version in range(3):
                r, = [r for r in tagged['loaded'] if r[1] == str(version)]
                assert list(map(int, r[3:])) == [[6, 8, 18][version], 2]
                programs.append(dict(version=version, program_id=int(r[2]), verified_instructions=int(r[3]), functions=2))
    for name, records in [('launch-files', files), ('launch-identities', identities), ('launch-policies', policies),
                          ('launch-samples', samples), ('launch-costs', costs), ('launch-outcomes', outcomes), ('launch-programs', programs)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
