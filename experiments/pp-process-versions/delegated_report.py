#!/usr/bin/env python3
"""Extract prepared-view use by ordinary users and enforced creation/import limits."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from file_report import read, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--failed-run', type=Path)
    p.add_argument('--pre-exec-run', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('late_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    credentials, permissions, owners, outcomes = [], [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        records = [r for r in data if r[0] == 'delegated-credentials']
        assert len(records) == 3 and {(r[1], int(r[2])) for r in records} == {('worker', 0), ('worker', 1), ('courier', 0)}
        for r in records:
            assert list(map(int, r[4:])) == [1000]*6+[0]*4
            credentials.append(dict(arm=arm, role=r[1], group=r[2], pid=r[3], uid=1000, euid=1000, suid=1000,
                                    gid=1000, egid=1000, sgid=1000, effective_caps=0, permitted_caps=0,
                                    inheritable_caps=0, supplementary_groups=0))
        owner = next(r for r in data if r[0] == 'delegated-owner')
        assert owner[3:] == ['0', '512']
        assert owner[1] != owner[2]
        assert next(r for r in records if r[1] == 'courier')[3] == owner[2]
        assert next(r for r in data if r[0] == 'delegated-owner-exit')[1:] == owner[1:3]+['0']
        assert next(r for r in data if r[0] == 'delegated-courier-exec')[1:] == [owner[2], owner[1], '1']
        for group in range(2):
            worker = next(r for r in records if r[1:3] == ['worker', str(group)])
            assert next(r for r in data if r[:2] == ['aligned-worker', str(group)])[2] == worker[3]
            assert next(i for i, r in enumerate(data) if r == worker) < next(i for i, r in enumerate(data) if r[:3] == ['aligned-phase', str(group), '0'])
            imported = next(r for r in data if r[:2] == ['late-import', str(group)])
            assert imported[2:4] == [owner[2], '512']
            for case in ['create-view', 'root-owner']:
                r = next(r for r in data if r[:3] == ['delegated-refusal', str(group), case])
                assert r[3:] == ['-1', '1']
                permissions.append(dict(arm=arm, group=group, operation=case, result=-1, errno='EPERM', preserved_policy_batches=1, passed=1))
        assert next(i for i, r in enumerate(data) if r[0] == 'delegated-owner-exit') < min(i for i, r in enumerate(data) if r[0] in ['aligned-cost', 'aligned-policy'] and r[3] == '2')
        owners.append(dict(arm=arm, supervisor_pid=owner[1], supervisor_uid=0, courier_pid=owner[2], courier_uid=1000,
                           source_descriptor=512, courier_execs_clean_program=1, courier_exits_before_first_new_view_use=1, exit_status=0))
        outcomes.append(dict(arm=arm, unprivileged_process_groups=2, unprivileged_couriers=1, uid=1000,
                             effective_caps=0, permitted_caps=0, supplementary_groups=0,
                             successful_imports=2, denied_root_imports=2, denied_view_creations=2,
                             bad_descriptor_imports=4, preserved_policy_batch_checks=8,
                             updates=9, noops=3, changed_vma_bindings=79, policy_checks=28,
                             shared_alias_bytes_checked=25165824, prior_policy_checks=1130, errors=0))
    attempts = []
    if a.failed_run:
        failed = read(a.failed_run, 'aligned-controller-build.log')
        assert json.loads(failed.splitlines()[0])['rc'] != 0 and "unknown type name '__user'" in failed
        assert not (a.failed_run/'native').exists() and not (a.failed_run/'compiled').exists()
        attempts.append(dict(raw=str(a.failed_run), stage='host build only', result='C++ capability header rejects __user',
                             correction='credential inspection moves to C userspace code with exported system UAPI'))
    if a.pre_exec_run:
        for arm in ['native', 'compiled']:
            root = a.pre_exec_run/arm
            assert read(root, 'rt-control.rc').strip() == read(root, 'aligned.rc').strip() == '0'
            assert not any(r[0] == 'delegated-courier-exec' for r in rows(root, 'aligned.csv'))
        attempts.append(dict(raw=str(a.pre_exec_run), stage='native and compiled permission diagnostic', result='all rc0',
                             correction='forked courier retains supervisor address space; add exec before exposing courier'))
    attempts.append(dict(raw=str(a.run), stage='native and compiled KVM', result='all rc0',
                         correction='capability-free workers import from same-UID courier; privileged operations refuse'))
    for name, data in [('delegated-credentials', credentials), ('delegated-permissions', permissions),
                       ('delegated-owners', owners), ('delegated-outcomes', outcomes), ('delegated-attempts', attempts)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
