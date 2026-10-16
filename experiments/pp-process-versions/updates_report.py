#!/usr/bin/env python3
"""Extract threaded view updates, actual VMA decisions, rollback and call costs."""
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
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    # Validate the earlier workload too, retaining only the shared-runtime and
    # unchanged-call-path summary tables beside this experiment's own results.
    with tempfile.TemporaryDirectory(prefix='pp-update-report-') as temporary:
        subprocess.run([sys.executable, str(Path(__file__).with_name('fork_report.py')),
                        '--run', str(a.run), '--out', temporary], check=True)
        for name in ['shared-runtime', 'reuse', 'call-path']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
    identities, policies, samples, costs, readers, refusals, retained, outcomes, programs, coexistence = [], [], [], [], [], [], [], [], [], []
    for arm in ['native', 'compiled']:
        records = rows(a.run/arm, 'aligned.csv')
        assert not [r for r in records if r[0] == 'update-error']
        tags = {tag: [r for r in records if r[0] == 'update-'+tag] for tag in
                ['identity', 'spawn', 'thread', 'policy', 'cost', 'reader', 'refusal', 'retained', 'worker', 'summary', 'loaded']}
        assert {name: len(tags[name]) for name in ['identity', 'spawn', 'thread', 'policy', 'cost', 'reader', 'refusal', 'retained', 'worker']} == dict(
            identity=2, spawn=2, thread=12, policy=192, cost=1536, reader=4, refusal=6, retained=48, worker=2)
        assert tags['summary'] == [['update-summary', arm, '2', '48', '0']]
        for group in range(2):
            ident, = [r for r in tags['identity'] if r[1] == str(group)]
            spawn, = [r for r in tags['spawn'] if r[1] == str(group)]
            worker, = [r for r in tags['worker'] if r[1] == str(group)]
            assert ident[2] == ident[4] == spawn[2] == worker[2] and ident[5:] == ['1000', '1000', '0'] and worker[3:] == ['0']
            for mode in range(2):
                threads = [r for r in tags['thread'] if r[1:3] == list(map(str, [group, mode]))]
                assert {(r[3], r[4]) for r in threads} == {('writer', '0'), ('writer', '1'), ('reader', '0')}
                assert len({r[5] for r in threads}) == 3 and all(r[5] != ident[2] for r in threads)
                for r in threads:
                    assert int(r[6]) == (group if r[3] == 'reader' else 2+group)
                    identities.append(dict(arm=arm, group=group, mode=mode, pid=ident[2], parent_pid=ident[3],
                                           process_group=ident[4], role=r[3], index=r[4], tid=r[5], cpu=r[6], uid=1000, effective_caps=0))
                reader, = [r for r in tags['reader'] if r[1:3] == list(map(str, [group, mode]))]
                allowed, denied, windows, failures = map(int, reader[3:])
                assert windows == allowed+denied and windows >= 6 and failures == 0
                readers.append(dict(arm=arm, group=group, mode=mode, windows=windows, calls_per_window=1024,
                                    allowed_windows=allowed, denied_windows=denied, mixed_or_invalid_windows=failures))
                for round_ in range(6):
                    for thread in range(2):
                        key = list(map(str, [group, mode, round_, thread]))
                        desired = (round_+thread+group) % 3
                        effective = desired if mode else (round_+1+group) % 3
                        chosen = [r for r in tags['policy'] if r[1:5] == key]
                        assert len(chosen) == 4
                        for shared in range(2):
                            for aligned in range(2):
                                r, = [r for r in chosen if r[7:9] == list(map(str, [shared, aligned]))]
                                assert list(map(int, r[5:7])) == [desired, effective]
                                address, actual, changed, passed = map(int, r[9:])
                                assert address % 65536 == (0 if aligned else 4096)
                                assert actual == decision(effective, shared, address) and changed >= 0 and passed == 1
                                policies.append(dict(arm=arm, group=group, mode=mode, round=round_, thread=thread,
                                                     requested_version=desired, effective_version=effective, shared=shared,
                                                     aligned=aligned, address=address, result=actual, changed_vmas=changed,
                                                     requested_result_mismatch=int(actual != decision(desired, shared, address)), data_passed=1))
                                windows = [s for s in tags['cost'] if s[1:5] == key and s[7:9] == list(map(str, [shared, aligned]))]
                                assert len(windows) == 8 and {int(s[9]) for s in windows} == set(range(8))
                                for s in windows:
                                    assert list(map(int, s[5:7])) == [desired, effective]
                                    base_address = int(s[10])
                                    assert address == base_address+round_*262144+thread*131072
                                    assert int(s[11]) == 1024 and int(s[13]) == 1024*actual and int(s[14]) > 0
                                    samples.append(dict(arm=arm, group=group, mode=mode, round=round_, thread=thread,
                                                        version=effective, shared=shared, aligned=aligned, window=int(s[9]),
                                                        calls=1024, cycles=int(s[12]), tsc_khz=int(s[14]),
                                                        ns_per_call=int(s[12])*1e6/1024/int(s[14])))
            versions = set()
            for test in range(3):
                r, = [r for r in tags['refusal'] if r[1:3] == list(map(str, [group, test]))]
                version, error, calls, flags = map(int, r[3:]);versions.add(version)
                assert version in range(3) and (error, calls, flags) == (9 if test < 2 else 22, int(test == 2), test % 2)
                refusals.append(dict(arm=arm, group=group, case=['negative-fd', 'closed-positive-fd', 'unrelated-file'][test],
                                     retained_version=version, error=error, callback_calls=calls, retained_cloexec=flags))
                selected = [s for s in tags['retained'] if s[1:3] == list(map(str, [group, test]))]
                assert len(selected) == 8
                assert {tuple(map(int, s[4:7])) for s in selected} == {(i, j, k) for i in range(2) for j in range(2) for k in range(2)}
                for s in selected:
                    assert int(s[3]) == version
                    shared, aligned, fresh, address, actual, total, passed = map(int, s[4:])
                    assert address % 65536 == (0 if aligned else 4096)
                    assert actual == decision(version, shared, address) and total == 1024*actual and passed == 1
                    retained.append(dict(arm=arm, group=group, test=test, version=version, shared=shared, aligned=aligned,
                                         fresh=fresh, address=address, result=actual, calls=1024, sum=total, passed=1))
            assert len(versions) == 1
        for mode in range(2):
            for round_ in range(6):
                # Both groups rendezvous after their two writers finish. The
                # last completed callback owns each mm until that rendezvous.
                versions = [int([r for r in tags['policy'] if r[1:4] == list(map(str, [g, mode, round_]))][-1][6]) for g in range(2)]
                coexistence.append(dict(arm=arm, mode=mode, round=round_, group0_version=versions[0], group1_version=versions[1],
                                        different_versions=int(versions[0] != versions[1])))
            assert any(r['different_versions'] for r in coexistence if r['arm'] == arm and r['mode'] == mode)
            selected = [r for r in policies if r['arm'] == arm and r['mode'] == mode]
            mismatches = sum(r['requested_result_mismatch'] for r in selected)
            assert len(selected) == 96 and mismatches == (32 if not mode else 0)
            outcomes.append(dict(arm=arm, mode=mode, busybox_process_groups=2, writer_threads=4, reader_threads=2,
                                 rounds_per_group=6, completed_updates=24, actual_split_requests=96,
                                 requested_result_mismatches=mismatches, shared_alias_checks=48, private_cow_checks=48,
                                 timed_writer_calls=768*1024, reader_calls=sum(r['windows']*1024 for r in readers if r['arm'] == arm and r['mode'] == mode),
                                 failed_update_cases=6 if mode else 0, retained_split_checks=48 if mode else 0, errors=0))
            for version in range(3):
                for shared in range(2):
                    for aligned in range(2):
                        values = sorted(s['ns_per_call'] for s in samples if
                                        (s['arm'], s['mode'], s['version'], s['shared'], s['aligned']) == (arm, mode, version, shared, aligned))
                        assert len(values) == 64
                        costs.append(dict(arm=arm, mode=mode, version=version, shared=shared, aligned=aligned,
                                          windows=len(values), calls_per_window=1024, median_ns_per_call=statistics.median(values),
                                          max_window_ns_per_call=max(values), extra_version_selection_instructions=0))
        if arm == 'compiled':
            assert len(tags['loaded']) == 3
            for version in range(3):
                r, = [r for r in tags['loaded'] if r[1] == str(version)]
                assert list(map(int, r[3:])) == [[6, 8, 18][version], 2]
                programs.append(dict(version=version, program_id=int(r[2]), verified_instructions=int(r[3]), functions=2))
    for name, records in [('update-identities', identities), ('update-policies', policies), ('update-samples', samples),
                          ('update-costs', costs), ('update-readers', readers), ('update-refusals', refusals),
                          ('update-retained', retained), ('update-outcomes', outcomes), ('update-programs', programs),
                          ('update-coexistence', coexistence)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
