#!/usr/bin/env python3
"""Extract object creation during successful and refused process-view updates."""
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
    with tempfile.TemporaryDirectory(prefix='pp-creation-report-') as temporary:
        subprocess.run([sys.executable, str(Path(__file__).with_name('evolve_report.py')),
                        '--run', str(a.run), '--out', temporary], check=True)
        for name in ['shared-runtime', 'reuse', 'call-path', 'update-outcomes', 'evolve-outcomes']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
    tables = {name: [] for name in ['identities', 'updates', 'policies', 'samples', 'costs', 'pending', 'refusals',
                                   'outcomes', 'programs', 'retirement', 'coexistence']}
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv');assert not [r for r in data if r[0] == 'creation-error']
        tags = {name: [r for r in data if r[0] == 'creation-'+name] for name in
                ['identity', 'spawn', 'summary', 'loaded', 'retired', 'constructed', 'attempt', 'pending', 'update', 'selection', 'policy', 'cost', 'refusal', 'worker']}
        assert {name: len(tags[name]) for name in ['identity', 'spawn', 'constructed', 'attempt', 'pending', 'update', 'selection', 'policy', 'cost', 'refusal', 'worker']} == dict(
            identity=2, spawn=2, constructed=48, attempt=48, pending=48, update=48, selection=48, policy=384, cost=3072, refusal=2, worker=2)
        assert tags['summary'] == [['creation-summary', arm, '2', '48', '0']]
        for group in range(2):
            identity, = [r for r in tags['identity'] if r[1] == str(group)]
            spawn, = [r for r in tags['spawn'] if r[1] == str(group)]
            worker, = [r for r in tags['worker'] if r[1] == str(group)]
            assert identity[2] == identity[4] == spawn[2] == worker[2] and identity[5:] == ['1000', '1000', '0'] and worker[3:] == ['0']
            tables['identities'].append(dict(arm=arm, group=group, pid=identity[2], parent_pid=identity[3], process_group=identity[4], uid=1000, effective_caps=0))
            refusal, = [r for r in tags['refusal'] if r[1] == str(group)]
            assert list(map(int, refusal[2:])) == [-1, 95, group, 1]
            tables['refusals'].append(dict(arm=arm, group=group, constructor_result=-1, constructor_errno=95, retained_version=group, following_constructor_succeeds=1))
            for mode in range(2):
                for round_ in range(6):
                    old=(round_+group) % 3;new=(old+1+round_//3) % 3
                    for success in range(2):
                        key=list(map(str, [group, mode, round_, success]));final=new if success else old;born=final if mode else new
                        update, = [r for r in tags['update'] if r[1:5] == key]
                        before, after, result, error = map(int, update[5:])
                        assert (before, after, result, error) == (old, new, 4 if success else -1, 0 if success else 5)
                        selection, = [r for r in tags['selection'] if r[1:5] == key]
                        assert list(map(int, selection[5:])) == [old, new, final, born, 0 if success else round_ % 2]
                        constructed, = [r for r in tags['constructed'] if r[1:5] == key]
                        assert list(map(int, constructed[5:])) == [born, 4]
                        pending, = [r for r in tags['pending'] if r[1:5] == key]
                        assert list(map(int, pending[5:])) == [new, 0 if mode else 1]
                        attempt, = [r for r in tags['attempt'] if r[1:5] == key]
                        tid, cpu, busy = map(int, attempt[5:]);assert tid != int(identity[2]) and cpu == group and busy == 16
                        tables['pending'].append(dict(arm=arm, group=group, mode=mode, round=round_, success=success,
                                                      selected_pending_version=new, constructor_callbacks_while_pending=0 if mode else 1,
                                                      creator_tid=tid, creator_cpu=cpu, owner_trylock_errno=busy))
                        tables['updates'].append(dict(arm=arm, group=group, mode=mode, round=round_, success=success, before=old, requested=new,
                                                      final=final, new_object_version=born, update_result=result, update_errno=error,
                                                      restored_cloexec=0 if success else round_ % 2))
        for r in tags['policy']:
            group, mode, round_, success, role, version, final, shared, aligned, address, actual, passed = map(int, r[1:])
            old=(round_+group) % 3;new=(old+1+round_//3) % 3;want=new if success else old
            assert final == want and version == (new if role and not mode else final)
            assert address % 65536 == (0 if aligned else 4096) and actual == decision(version, shared, address) and passed == 1
            tables['policies'].append(dict(arm=arm, group=group, mode=mode, round=round_, success=success, role=role,
                                           bound_version=version, final_selector_version=final, shared=shared, aligned=aligned, address=address,
                                           result=actual, requested_result_mismatch=int(actual != decision(final, shared, address)),
                                           uncommitted_object=int(bool(role) and version != final), data_passed=passed))
            prefix=list(map(str, [group, mode, round_, success, role, version, shared, aligned]))
            selected=[s for s in tags['cost'] if s[1:9] == prefix]
            assert len(selected) == 8 and {int(s[9]) for s in selected} == set(range(8))
            for s in selected:
                window, sample_address, calls, cycles, total, khz = map(int, s[9:])
                assert sample_address == address and calls == 1024 and total == 1024*actual and khz > 0
                tables['samples'].append(dict(arm=arm, group=group, mode=mode, round=round_, success=success, role=role, version=version,
                                              shared=shared, aligned=aligned, window=window, calls=calls, cycles=cycles, tsc_khz=khz, ns_per_call=cycles*1e6/calls/khz))
        for mode in range(2):
            for success in range(2):
                selected=[r for r in tables['policies'] if (r['arm'], r['mode'], r['success']) == (arm, mode, success)]
                assert len(selected) == 96
                wrong=sum(r['requested_result_mismatch'] for r in selected);uncommitted=sum(r['uncommitted_object'] for r in selected)
                assert wrong == (32 if not mode and not success else 0) and uncommitted == (48 if not mode and not success else 0)
                tables['outcomes'].append(dict(arm=arm, mode=mode, success=success, busybox_groups=2, updates=12,
                                               constructed_objects=48, uncommitted_objects=uncommitted, wrong_policy_results=wrong,
                                               actual_split_requests=96, shared_alias_checks=48, private_cow_checks=48, timed_calls=786432, errors=0))
                for round_ in range(6):
                    versions=[((round_+g) % 3+1+round_//3) % 3 if success else (round_+g) % 3 for g in range(2)]
                    assert versions[0] != versions[1]
                    tables['coexistence'].append(dict(arm=arm, mode=mode, round=round_, success=success,
                                                      group0_selector_version=versions[0], group1_selector_version=versions[1],
                                                      rendezvous_after_outcome=success, different_versions=1))
                for role in range(2):
                    for version in range(3):
                        for shared in range(2):
                            for aligned in range(2):
                                values=[s['ns_per_call'] for s in tables['samples'] if
                                        (s['arm'], s['mode'], s['success'], s['role'], s['version'], s['shared'], s['aligned']) == (arm, mode, success, role, version, shared, aligned)]
                                assert len(values) == 32
                                tables['costs'].append(dict(arm=arm, mode=mode, success=success, role=role, version=version, shared=shared, aligned=aligned,
                                                            windows=32, calls_per_window=1024, median_ns_per_call=statistics.median(values),
                                                            max_window_ns_per_call=max(values), extra_version_selection_instructions=0))
        assert len(tags['loaded']) == len(tags['retired']) == (3 if arm == 'compiled' else 0)
        for r in tags['loaded']:
            version, identifier, processed, functions = map(int, r[1:]);assert processed == [6, 8, 18][version] and functions == 2
            tables['programs'].append(dict(version=version, program_id=identifier, verified_instructions=processed, functions=functions))
            retired, = [s for s in tags['retired'] if s[1] == str(identifier)];assert retired[2:] == ['0']
            tables['retirement'].append(dict(program_id=identifier, present_after_workers_and_views_close=0))
    for name, data in tables.items():
        with (a.out/('creation-'+name+'.csv')).open('w', newline='') as stream:
            writer=csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n');writer.writeheader();writer.writerows(data)
        assert (a.out/('creation-'+name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
