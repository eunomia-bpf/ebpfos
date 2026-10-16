#!/usr/bin/env python3
"""Extract private-mm entry, shared-object scope, exec and policy-call costs."""
import argparse
import csv
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
from file_report import rows
from field_report import decision


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args();a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pp-private-report-') as temporary:
        subprocess.run([sys.executable, str(Path(__file__).with_name('launch_report.py')),
                        '--run', str(a.run), '--out', temporary], check=True)
        for name in ['shared-runtime', 'reuse', 'call-path', 'launch-outcomes']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
    shared_rows, threads, identities, checks, samples, costs, outcomes, programs, exec_outcomes = [], [], [], [], [], [], [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        assert not [r for r in data if r[0] == 'private-error']
        tags = {n: [r for r in data if r[0] == 'private-'+n] for n in
                ['child', 'parent', 'cost', 'thread', 'before-exec', 'after-exec', 'exec-parent', 'summary', 'loaded']}
        assert {n: len(tags[n]) for n in ['child', 'parent', 'cost', 'thread', 'before-exec', 'after-exec', 'exec-parent']} == dict(
            child=12, parent=12, cost=384, thread=2, **{'before-exec': 2, 'after-exec': 2, 'exec-parent': 1})
        assert tags['summary'] == [['private-summary', arm, '12', '2', '2', '0']]
        for mode in range(2):
            for test in range(3):
                for files in range(2):
                    key = list(map(str, [mode, test, files]));before, after = test, (test+1) % 3
                    shared, aligned = int(test == 2), int(test != 0)
                    effective = before if mode else after
                    r, = [r for r in tags['child'] if r[1:4] == key]
                    result, error, gen, changed, tid, pid, group, requested, parent, uid, gid = map(int, r[4:])
                    assert (result, error, gen) == (-1, 22, before) if mode else (result, error, gen) == (127, 0, after)
                    assert changed == -1 if mode else changed > 0
                    assert tid == pid == group and requested == after and uid == gid == 1000
                    p_, = [r for r in tags['parent'] if r[1:4] == key]
                    assert list(map(int, p_[4:8])) == [before, effective, shared, aligned]
                    actual, desired, flags, observed_pid, passed = map(int, p_[8:])
                    address_mod = 0 if aligned else 4096
                    assert actual == decision(effective, shared, address_mod) and desired == decision(before, shared, address_mod)
                    assert actual != desired if not mode else actual == desired
                    assert flags == int(mode and files) and observed_pid == pid and passed == 1
                    shared_rows.append(dict(arm=arm, mode=mode, test=test, clone_files=files, original_version=before,
                                            requested_child_version=after, effective_object_version=effective, entry_result=result,
                                            entry_errno=error, rebound_vmas=changed, child_pid=pid, parent_pid=parent,
                                            parent_selector_version=before, shared=shared, aligned=aligned,
                                            parent_result=actual, original_result=desired, parent_sentinel_cloexec=flags, data_passed=1))
                    selected = [r for r in tags['cost'] if r[1:4] == key]
                    assert len(selected) == 32 and {int(r[8]) for r in selected} == set(range(32))
                    for s in selected:
                        assert list(map(int, s[4:8])) == [before, effective, shared, aligned]
                        assert int(s[9]) % 65536 == address_mod
                        assert int(s[10]) == 1024 and int(s[12]) == 1024*actual and int(s[13]) > 0
                        samples.append(dict(arm=arm, mode=mode, test=test, clone_files=files, version=effective, shared=shared,
                                            aligned=aligned, window=int(s[8]), calls=1024, cycles=int(s[11]), tsc_khz=int(s[13]),
                                            ns_per_call=int(s[11])*1e6/1024/int(s[13])))
            r, = [r for r in tags['thread'] if r[1] == str(mode)]
            result, error, caller, observer, flags, pid, tid, other, passed = map(int, r[2:])
            assert (result, error, caller, observer, flags) == ((-1, 22, 0, 0, 1) if mode else (127, 0, 1, 0, 0))
            assert pid == tid and other != tid and passed == 1
            threads.append(dict(arm=arm, mode=mode, entry_result=result, entry_errno=error, caller_version=caller,
                                sibling_version=observer, sibling_sentinel_cloexec=flags, pid=pid, caller_tid=tid, sibling_tid=other, passed=1))
            outcomes.append(dict(arm=arm, mode=mode, shared_mm_cases=6, parent_policy_mismatches=0 if mode else 6,
                                 rejected_shared_mm_entries=6 if mode else 0, thread_group_entry_refusals=mode,
                                 parent_timed_calls=196608, data_checks=6, errors=0))
            selected_samples = [r for r in samples if r['arm'] == arm and r['mode'] == mode]
            for test in range(3):
                ns = [r['ns_per_call'] for r in selected_samples if r['test'] == test]
                costs.append(dict(arm=arm, scope='shared-mm-parent', mode=mode, version=test if mode else (test+1) % 3,
                                  shared=int(test == 2), aligned=int(test != 0), windows=len(ns), calls_per_window=1024,
                                  median_ns_per_call=statistics.median(ns), max_window_ns_per_call=max(ns)))
        assert tags['exec-parent'] == [['private-exec-parent', '0', '1024', '-22528', '128', '129', '1']]
        launched = {n: [r for r in data if r[0] == 'private-exec-'+n] for n in ['identity', 'fd', 'policy', 'cost', 'worker']}
        assert {n: len(v) for n, v in launched.items()} == dict(identity=2, fd=2, policy=8, cost=256, worker=2)
        for group in range(2):
            version=group+1;key=['1', '0', str(group)]
            before, = [r for r in tags['before-exec'] if r[1] == str(group)]
            after, = [r for r in tags['after-exec'] if r[1] == str(group)]
            identity, = [r for r in launched['identity'] if r[1:4] == key]
            pid=identity[7]
            assert before[2:] == [pid, '-1', '22', '0'] and after[2:] == [pid, '127', '0']
            assert list(map(int, identity[4:7])) == [version, version, 0] and identity[9] == pid and identity[10:] == ['1000', '1000', '0']
            descriptor, = [r for r in launched['fd'] if r[1:4] == key];assert descriptor[4:] == ['1', '0']
            worker, = [r for r in launched['worker'] if r[1:4] == key];assert worker[4:] == [pid, '0']
            identities.append(dict(arm=arm, group=group, version=version, pid=pid, parent_pid=identity[8], process_group=identity[9], uid=1000,
                                   before_exec_result=-1, before_exec_errno=22, after_exec_result=127, after_exec_errno=0, caps=0))
            for shared in range(2):
                for aligned in range(2):
                    r, = [r for r in launched['policy'] if r[1:4] == key and r[7:9] == list(map(str, [shared, aligned]))]
                    address=int(r[9]);want=decision(version, shared, address)
                    assert list(map(int, r[4:7])) == [version, version, 0] and address % 65536 == (0 if aligned else 4096)
                    assert list(map(int, r[10:])) == [0, 1, want, 1, 1]
                    checks.append(dict(arm=arm, group=group, version=version, shared=shared, aligned=aligned, result=want, address=address, data_passed=1))
                    chosen = [r for r in launched['cost'] if r[1:4] == key and r[6:8] == list(map(str, [shared, aligned]))]
                    assert len(chosen) == 32 and {int(s[8]) for s in chosen} == set(range(32))
                    ns=[]
                    for s in chosen:
                        assert list(map(int, s[4:6])) == [version, version] and int(s[9]) == address
                        assert int(s[10]) == 1024 and int(s[12]) == 1024*want and int(s[13]) > 0
                        value=int(s[11])*1e6/1024/int(s[13]);ns.append(value)
                        samples.append(dict(arm=arm, mode=2, test=group, clone_files=1, version=version, shared=shared, aligned=aligned,
                                            window=int(s[8]), calls=1024, cycles=int(s[11]), tsc_khz=int(s[13]), ns_per_call=value))
                    costs.append(dict(arm=arm, scope='after-exec', mode=2, version=version, shared=shared, aligned=aligned, windows=32,
                                      calls_per_window=1024, median_ns_per_call=statistics.median(ns), max_window_ns_per_call=max(ns)))
        exec_outcomes.append(dict(arm=arm, busybox_groups=2, policy_versions=2, shared_mm_refusals_before_exec=2,
                                  private_entries_after_exec=2, actual_split_requests=8, shared_alias_checks=4, private_cow_checks=4,
                                  timed_calls=262144, retained_parent_calls=1024, retained_parent_bytes=2, errors=0))
        if arm == 'compiled':
            assert len(tags['loaded']) == 3
            for r in tags['loaded']:
                version, identifier, processed, functions=map(int, r[1:]);assert processed == [6, 8, 18][version] and functions == 2
                programs.append(dict(version=version, program_id=identifier, verified_instructions=processed, functions=functions))
    for name, data in [('private-shared-mm', shared_rows), ('private-threads', threads), ('private-identities', identities),
                       ('private-checks', checks), ('private-samples', samples), ('private-costs', costs), ('private-outcomes', outcomes),
                       ('private-programs', programs), ('private-exec-outcomes', exec_outcomes)]:
        with (a.out/(name+'.csv')).open('w', newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
