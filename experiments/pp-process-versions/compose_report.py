#!/usr/bin/env python3
"""Extract immutable view composition, graph sharing, lifetime and real calls."""
import argparse
import csv
from pathlib import Path
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from file_report import rows, read
from field_report import decision


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pp-compose-report-') as temporary:
        subprocess.run([sys.executable, str(Path(__file__).with_name('fork_report.py')),
                        '--run', str(a.run), '--out', temporary, '--rebased'], check=True)
        for name in ['shared-runtime', 'reuse', 'call-path']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
        inputs = json.loads(read(a.run, 'compose-inputs.json'))
        subprocess.run([sys.executable, str(Path(__file__).with_name('integrated_image_report.py')),
                        '--image-run', inputs['image_run'], '--rt-image', 'results/rt-export-symbol-20261016-01/execution-image/vmlinux',
                        '--rebase-run', str(a.run), '--out', temporary], check=True)
        for name in ['image-types', 'rebase']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
    tables, members, checks, samples, costs, refusals, lifetime, programs, identities, outcomes = [], [], [], [], [], [], [], [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        assert not [r for r in data if r[0] == 'compose-error']
        tags = {n: [r for r in data if r[0] == 'compose-'+n] for n in
                ['loaded', 'view', 'member', 'refusal', 'managers-closed', 'lifetime', 'spawn', 'summary']}
        assert tags['summary'] == [['compose-summary', arm, '2', '8', '6', '0']]
        assert tags['managers-closed'] == [['compose-managers-closed', '1']]
        assert len(tags['loaded']) == (5 if arm == 'compiled' else 1)
        for r in tags['loaded']:
            label, identifier, processed, functions = r[1], *map(int, r[2:])
            assert functions == (1 if label == 'manager' else 2)
            if label != 'manager':
                assert processed == {'0': 6, '1': 8, '2': 18, 'shared': 14}[label]
            programs.append(dict(arm=arm, role=label, program_id=identifier, verified_instructions=processed, functions=functions))
        loaded = {r[1]: int(r[2]) for r in tags['loaded']}
        assert len(tags['view']) == 5
        observed = {}
        for stage, generation, count in [('base', 0, 2 if arm == 'compiled' else 1), ('source1', 1, 1), ('source2', 2, 1),
                                         ('derived1', 101, 2 if arm == 'compiled' else 1), ('derived2', 102, 2 if arm == 'compiled' else 1)]:
            r, = [r for r in tags['view'] if r[1] == stage]
            assert list(map(int, r[2:])) == [generation, count]
            exports = [tuple(map(int, r[2:])) for r in tags['member'] if r[1] == stage]
            assert len(exports) == count
            observed[stage] = exports
            tables.append(dict(arm=arm, view=stage, generation=generation, exports=count))
            for native, program in exports:
                members.append(dict(arm=arm, view=stage, native_function=native, program_id=program))
        memory = observed['base'][0][0]
        for stage, policy in [('base', '0'), ('source1', '1'), ('source2', '2'), ('derived1', '1'), ('derived2', '2')]:
            assert observed[stage][0] == (memory, loaded[policy] if arm == 'compiled' else 0)
        if arm == 'compiled':
            assert observed['base'][1] == observed['derived1'][1] == observed['derived2'][1]
            assert observed['base'][1][0] != memory and observed['base'][1][1] == loaded['shared']
            assert len(tags['lifetime']) == 8
            for stage in ['derived-only', 'retired']:
                for policy in ['0', '1', '2', 'shared']:
                    r, = [r for r in tags['lifetime'] if r[1:3] == [stage, str(loaded[policy])]]
                    expected = int(stage == 'derived-only' and policy != '0')
                    assert list(map(int, r[3:])) == [expected, 1]
                    lifetime.append(dict(role=policy, stage=stage, program_id=loaded[policy], present=expected, passed=1))
        else:
            assert not tags['lifetime']
        expected_refusals = [('missing-base', -9), ('unrelated-base', -22), ('missing-source', -9),
                             ('missing-export', -2), ('duplicate-export', -76), ('last-import-missing', -2)]
        assert len(tags['refusal']) == 6
        for name, error in expected_refusals:
            r, = [r for r in tags['refusal'] if r[1] == name]
            assert list(map(int, r[2:])) == [error, 1024, -22528, 1]
            refusals.append(dict(arm=arm, case=name, result=error, retained_calls=1024, retained_sum=-22528, base_unchanged=1))
        launch = {n: [r for r in data if r[0] == 'launch-'+n] for n in ['identity', 'fd', 'policy', 'cost', 'worker']}
        assert {n: len(v) for n, v in launch.items()} == dict(identity=2, fd=2, policy=8, cost=256, worker=2)
        for group in range(2):
            key = ['1', '0', str(group)]
            version = group+1
            identity, = [r for r in launch['identity'] if r[1:4] == key]
            assert list(map(int, identity[4:7])) == [version, version, 0]
            assert identity[7] == identity[9] and identity[10:] == ['1000', '1000', '0']
            spawn, = [r for r in tags['spawn'] if r[1] == str(group)]
            assert spawn[2] == identity[7]
            descriptor, = [r for r in launch['fd'] if r[1:4] == key]
            assert descriptor[4:] == ['1', '0']
            worker, = [r for r in launch['worker'] if r[1:4] == key]
            assert worker[4:] == [identity[7], '0']
            identities.append(dict(arm=arm, group=group, version=version, pid=identity[7], parent_pid=identity[8],
                                   process_group=identity[9], uid=1000, effective_caps=0))
            for shared in range(2):
                for aligned in range(2):
                    r, = [r for r in launch['policy'] if r[1:4] == key and r[7:9] == list(map(str, [shared, aligned]))]
                    assert list(map(int, r[4:7])) == [version, version, 0]
                    address = int(r[9]);want = decision(version, shared, address)
                    assert address % 65536 == (0 if aligned else 4096)
                    assert list(map(int, r[10:])) == [0, 1, want, 1, 1]
                    checks.append(dict(arm=arm, group=group, version=version, shared=shared, aligned=aligned,
                                       address=address, result=want, data_passed=1))
                    selected = [r for r in launch['cost'] if r[1:4] == key and r[6:8] == list(map(str, [shared, aligned]))]
                    assert len(selected) == 32 and {int(r[8]) for r in selected} == set(range(32))
                    for r in selected:
                        assert list(map(int, r[4:6])) == [version, version]
                        assert int(r[9]) == address and int(r[10]) == 1024 and int(r[12]) == 1024*want and int(r[13]) > 0
                        samples.append(dict(arm=arm, group=group, version=version, shared=shared, aligned=aligned,
                                            window=int(r[8]), calls=1024, cycles=int(r[11]), tsc_khz=int(r[13]),
                                            ns_per_call=int(r[11])*1e6/1024/int(r[13])))
                    ns = [r['ns_per_call'] for r in samples if (r['arm'], r['group'], r['shared'], r['aligned']) == (arm, group, shared, aligned)]
                    costs.append(dict(arm=arm, version=version, shared=shared, aligned=aligned, windows=32, calls_per_window=1024,
                                      median_ns_per_call=statistics.median(ns), max_window_ns_per_call=max(ns), extra_version_selection_instructions=0))
        outcomes.append(dict(arm=arm, busybox_groups=2, derived_views=2, policy_versions=2, split_decisions=8,
                             shared_alias_checks=4, private_cow_checks=4, timed_calls=262144, failed_compositions=6,
                             retained_calls_after_refusals=6144, errors=0))
    for name, data in [('compose-tables', tables), ('compose-members', members), ('compose-checks', checks),
                       ('compose-samples', samples), ('compose-costs', costs), ('compose-refusals', refusals),
                       ('compose-lifetime', lifetime), ('compose-programs', programs), ('compose-identities', identities), ('compose-outcomes', outcomes)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(data)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
