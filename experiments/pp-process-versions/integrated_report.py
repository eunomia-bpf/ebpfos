#!/usr/bin/env python3
"""Extract process views exercised with RT's complete shared ready set active."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
from file_report import read, rows
from aligned_report import result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--field-policy', action='store_true')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('three_policy_report.py')),
                    '--run', str(a.run), '--out', str(a.out), '--standalone'], check=True)
    shared, contexts, credentials, phases, costs, programs, progress, permissions = [], [], [], [], [], [], [], []
    oracle = None
    versions = [[0, 0, 2, 0, 2, 1], [1, 2, 1, 2, 0, 2]]
    for arm in ['native', 'compiled']:
        root = a.run/arm
        assert read(root, 'controller.rc').strip() == read(root, 'aligned.rc').strip() == '0'
        assert [read(root, name).strip() for name in ['clock-before', 'clock-after']] == ['tsc', 'tsc']
        kernel = read(root, 'kernel.log')
        assert all(word not in kernel for word in ['BUG:', 'WARNING:', 'Oops:', 'Kernel panic'])
        summary = json.loads(read(root, 'summary.json'))
        expected = 272 if arm == 'compiled' else 0
        assert summary['linked_in_place'] == summary['peak_active'] == summary['rolled_back'] == expected
        assert not summary['errors'] and summary['workload_ok']
        assert summary['load_failures'] == summary['cold_failures'] == summary['offered_cold_failures'] == 0
        patches = rows(root, 'entry-bytes.csv', True)
        assert all(r['matched'] == '1' for r in patches)
        blocks = list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n', read(root, 'workload.log'), re.S))
        assert blocks and all(m[4] == '0' for m in blocks)
        if oracle is None:
            oracle = blocks[0][3]
        assert all(m[3] == oracle for m in blocks)
        assert any(int(m[2]) == (expected if expected else 1) for m in blocks)
        shared.append(dict(arm=arm, linked_together=expected, scheduler_functions=summary['kernel_sched'],
                           restored=summary['rolled_back'], waves=summary['waves'], entry_byte_checks=len(patches),
                           complete_native_matching_blocks=len(blocks), new_shared_function_timing_samples=summary['new_timing_samples'], errors=0))
        data = rows(root, 'aligned.csv')
        workers = [r for r in data if r[0] == 'aligned-worker']
        assert len(workers) == 2 and all(r[2] == r[3] and r[4:] == ['2', '1'] for r in workers)
        assert len({r[3] for r in workers}) == 2
        context = [r for r in data if r[0] == 'integrated-context']
        assert len(context) == 2 and [r[1] for r in context] == ['before', 'after']
        assert context[0][2:] == context[1][2:]
        assert list(map(int, context[0][2:5])) == [expected or 1, expected, expected or 1]
        for r in context:
            contexts.append(dict(arm=arm, stage=r[1], rt_workload_phase=r[2], shared_bindings=r[3], pp_controller_pid=r[5], passed=1))
        ids = [r for r in data if r[0] == 'delegated-credentials']
        assert len(ids) == 3 and {(r[1], int(r[2])) for r in ids} == {('worker', 0), ('worker', 1), ('courier', 0)}
        for r in ids:
            assert list(map(int, r[4:])) == [1000]*6+[0]*4
            if r[1] == 'worker':
                assert next(w for w in workers if w[1] == r[2])[2] == r[3]
            credentials.append(dict(arm=arm, role=r[1], group=r[2], pid=r[3], uid=1000, euid=1000, suid=1000,
                                    gid=1000, egid=1000, sgid=1000, effective_caps=0, permitted_caps=0, inheritable_caps=0, supplementary_groups=0))
        owner = next(r for r in data if r[0] == 'delegated-owner')
        assert next(r for r in data if r[0] == 'delegated-courier-exec')[1:] == [owner[2], owner[1], '1']
        assert next(r for r in data if r[0] == 'delegated-owner-exit')[1:] == owner[1:3]+['0']
        assert next(i for i, r in enumerate(data) if r[0] == 'delegated-owner-exit') < min(i for i, r in enumerate(data) if r[0] in ['aligned-cost', 'aligned-policy'] and r[3] == '2')
        total = 0
        for group in range(2):
            before, prior = 3, group
            assert next(r for r in data if r[:2] == ['late-import', str(group)])[2:4] == [owner[2], '512']
            for phase, version in enumerate(versions[group]):
                r = next(r for r in data if r[:3] == ['aligned-phase', str(group), str(phase)])
                changed = 0 if prior == version else before
                selected = [x for x in data if x[:3] == ['aligned-policy', str(group), str(phase)]]
                assert len(selected) == 2
                for x in selected:
                    assert int(x[3]) == version and int(x[5]) == result(version, int(x[4])) and x[6] == '1'
                after = before+2*sum(x[5] == '0' for x in selected)
                assert list(map(int, r[3:])) == [version, changed, after, 2097152, 1]
                phases.append(dict(arm=arm, group=group, phase=phase, version=version, changed_vmas=changed, vmas_after=after, shared_bytes_checked=2097152, errors=0))
                total += changed
                before, prior = after, version
            for tag, cases in [('delegated-refusal', ['create-view', 'root-owner']), ('late-refusal', ['missing-source', 'closed-source'])]:
                for case in cases:
                    r = next(r for r in data if r[:3] == [tag, str(group), case])
                    code = -1 if tag == 'delegated-refusal' else -9
                    assert r[3:] == [str(code), '1']
                    permissions.append(dict(arm=arm, group=group, operation=case, result=code, unchanged_policy_batches=1, passed=1))
            r = next(r for r in data if r[:2] == ['late-publication-progress', str(group)])
            before, after, delta, batch = map(int, r[2:])
            assert after-before == delta and batch == 1024
            progress.append(dict(arm=arm, group=group, before_batches=before, after_batches=after,
                                 minimum_whole_policy_calls=max(0, delta-1)*batch))
        assert total == 79
        assert next(r for r in data if r[0] == 'aligned-summary')[1:] == [arm, '2', '3', '6', '28', '25165824', '0']
        measured = [r for r in data if r[0] == 'aligned-cost']
        assert len(measured) == 3072
        for version in range(3):
            for kind in range(2):
                selected = [r for r in measured if r[3:5] == [str(version), str(kind)]]
                count = 128*sum(v.count(version) for v in versions)
                assert len(selected) == count
                for r in selected:
                    assert int(r[6]) % 65536 == (0 if kind else 4096)
                    assert int(r[7]) == 1024 and int(r[9]) == 1024*result(version, int(r[6]))
                ns = sorted(int(r[8])*1e6/int(r[7])/int(r[10]) for r in selected)
                costs.append(dict(arm=arm, version=version, argument='aligned' if kind else 'unaligned', windows=count,
                                  calls_per_window=1024, median_ns_per_call=statistics.median(ns),
                                  p99_window_ns_per_call=ns[math.ceil(.99*count)-1], max_window_ns_per_call=max(ns), extra_version_selection_instructions=0))
        if arm == 'compiled':
            manager = next(r for r in data if r[0] == 'integrated-manager')
            assert manager[2:] == ['21', '1']
            requests = [r for path in root.glob('manager-*.csv.gz') for r in rows(root, path.name[:-3])]
            assert len(requests) == 3 and all(int(r[6]) >= 0 and r[1] == manager[1] for r in requests)
            for version in range(3):
                r = next(r for r in data if r[:2] == ['aligned-loaded', str(version)])
                assert list(map(int, r[3:])) == [[6, 8, 18 if a.field_policy else 11][version], 2]
                programs.append(dict(version=version, program_id=r[2], processed_instructions=r[3], functions=2))
                for stage in ['m', 'k']:
                    assert next(x for x in data if x[:4] == ['aligned-lifetime', str(version), r[2], stage])[4:] == [str(int(stage == 'm' and version != 0)), '1']
    for name, records in [('shared-runtime', shared), ('contexts', contexts), ('credentials', credentials),
                          ('phases', phases), ('costs', costs), ('programs', programs), ('progress', progress), ('permissions', permissions)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000
    caller = json.loads(read(a.run, 'call-prefix-comparison.json'))
    assert caller['unchanged'] and caller['before'] == caller['after'] and caller['after']
    with (a.out/'call-path.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['caller', 'compared_prefix_bytes', 'unchanged', 'extra_version_selection_instructions'], lineterminator='\n')
        writer.writeheader()
        writer.writerow(dict(caller='__split_vma', compared_prefix_bytes=len(bytes.fromhex(caller['after'])), unchanged=True, extra_version_selection_instructions=0))


if __name__ == '__main__':
    main()
