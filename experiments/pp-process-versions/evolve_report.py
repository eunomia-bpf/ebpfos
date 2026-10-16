#!/usr/bin/env python3
"""Extract serialized evolution, stale-base losses and real VMA policy calls."""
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
    with tempfile.TemporaryDirectory(prefix='pp-evolve-report-') as temporary:
        subprocess.run([sys.executable, str(Path(__file__).with_name('updates_report.py')),
                        '--run', str(a.run), '--out', temporary], check=True)
        for name in ['shared-runtime', 'reuse', 'call-path', 'update-outcomes']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
    tables = {name: [] for name in ['identities', 'selections', 'policies', 'samples', 'costs', 'readers',
                                   'refusals', 'retained', 'outcomes', 'programs', 'retirement']}
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        assert not [r for r in data if r[0] in ['evolve-error', 'evolve-control-error']]
        tags = {name: [r for r in data if r[0] == 'evolve-'+name] for name in
                ['identity', 'spawn', 'selection', 'policy', 'cost', 'reader', 'refusal', 'retained', 'loaded', 'retired', 'summary', 'worker']}
        assert {n: len(tags[n]) for n in ['identity', 'spawn', 'selection', 'policy', 'cost', 'reader', 'refusal', 'retained', 'worker']} == dict(
            identity=2, spawn=2, selection=16, policy=96, cost=2080, reader=16, refusal=8, retained=32, worker=2)
        assert tags['summary'] == [['evolve-summary', arm, '2', '16', '8', '0']]
        loaded = {int(r[1]): int(r[2]) for r in tags['loaded']}
        assert len(loaded) == (5 if arm == 'compiled' else 0)
        for r in tags['loaded']:
            role, identifier, processed, functions = map(int, r[1:])
            assert processed == [6, 8, 18, 14, 14][role] and functions == 2
            tables['programs'].append(dict(arm=arm, role=role, program_id=identifier, verified_instructions=processed, functions=functions))
        assert len(tags['retired']) == len(loaded)
        for r in tags['retired']:
            identifier, present = map(int, r[1:]);assert identifier in loaded.values() and present == 0
            tables['retirement'].append(dict(arm=arm, program_id=identifier, present_after_workers_and_sources_close=present))
        for group in range(2):
            identity, = [r for r in tags['identity'] if r[1] == str(group)]
            spawn, = [r for r in tags['spawn'] if r[1] == str(group)]
            worker, = [r for r in tags['worker'] if r[1] == str(group)]
            assert identity[2] == identity[4] == spawn[2] == worker[2] and identity[5] == '0' and worker[3:] == ['0']
            assert bool(int(identity[6])) == (arm == 'compiled') and int(identity[8]) == 21 and identity[9] == '1'
            tables['identities'].append(dict(arm=arm, group=group, pid=identity[2], parent_pid=identity[3], process_group=identity[4],
                                              uid=0, manager_program=int(identity[7]), manager_verified_instructions=21))
            for mode in range(2):
                for round_ in range(4):
                    key = list(map(str, [group, mode, round_]));desired = 1+(round_+group) % 2;effective = desired if mode else 0
                    r, = [r for r in tags['selection'] if r[1:4] == key]
                    actual_desired, actual_effective, generation, memory, scheduler = map(int, r[4:])
                    assert (actual_desired, actual_effective) == (desired, effective)
                    assert generation in [100+round_*2, 101+round_*2] if mode else generation == 101+round_*2
                    assert memory == (loaded[effective] if arm == 'compiled' else 0)
                    assert scheduler == (loaded[4] if arm == 'compiled' else 0)
                    tables['selections'].append(dict(arm=arm, group=group, mode=mode, round=round_, requested_version=desired,
                                                     effective_version=effective, generation=generation, memory_program=memory, scheduler_program=scheduler))
                    reader, = [r for r in tags['reader'] if r[1:4] == key]
                    allowed, denied, failures = map(int, reader[4:]);assert allowed+denied >= 1 and failures == 0
                    if mode:
                        assert allowed >= 1 and denied >= 1
                    tables['readers'].append(dict(arm=arm, group=group, mode=mode, round=round_, allowed_windows=allowed,
                                                  denied_windows=denied, calls=(allowed+denied)*1024, invalid_windows=failures))
            for test in range(4):
                r, = [r for r in tags['refusal'] if r[1:3] == list(map(str, [group, test]))]
                version, error, calls, flags, generation, passed = map(int, r[3:])
                assert version == 2-group and (error, calls, flags, passed) == ([9, 2, 76, 5][test], int(test == 3), test % 2, 1)
                tables['refusals'].append(dict(arm=arm, group=group, test=test, version=version, error=error,
                                               apply_calls=calls, restored_cloexec=flags, retained_generation=generation, passed=passed))
        for r in tags['policy']:
            group, mode, round_, version, fresh, shared, aligned, address, actual, passed = map(int, r[1:])
            assert address % 65536 == (0 if aligned else 4096)
            assert version == (1+(round_+group) % 2 if mode else 0) and actual == decision(version, shared, address) and passed == 1
            key = list(map(str, [group, mode, round_, version, fresh, shared, aligned]))
            chosen = [s for s in tags['cost'] if s[1:8] == key]
            assert len(chosen) == (1 if fresh else 32) and {int(s[8]) for s in chosen} == set(range(len(chosen)))
            for s in chosen:
                window, sample_address, calls, cycles, total, khz = map(int, s[8:])
                assert sample_address == address and calls == 1024 and total == 1024*actual and khz > 0
                tables['samples'].append(dict(arm=arm, group=group, mode=mode, round=round_, version=version, fresh=fresh,
                                              shared=shared, aligned=aligned, window=window, calls=calls, cycles=cycles, tsc_khz=khz,
                                              ns_per_call=cycles*1e6/calls/khz))
            desired = 1+(round_+group) % 2
            tables['policies'].append(dict(arm=arm, group=group, mode=mode, round=round_, version=version, fresh=fresh, shared=shared,
                                           aligned=aligned, address=address, result=actual,
                                           requested_result_mismatch=int(actual != decision(desired, shared, address)), data_passed=passed))
        for r in tags['retained']:
            group, test, version, shared, aligned, address, actual, passed = map(int, r[1:])
            assert version == 2-group and actual == decision(version, shared, address) and passed == 1
            assert address % 65536 == (0 if aligned else 4096)
            tables['retained'].append(dict(arm=arm, group=group, test=test, version=version, shared=shared, aligned=aligned,
                                           address=address, result=actual, passed=passed))
        for mode in range(2):
            samples = [r for r in tables['samples'] if r['arm'] == arm and r['mode'] == mode and not r['fresh']]
            policies = [r for r in tables['policies'] if r['arm'] == arm and r['mode'] == mode and not r['fresh']]
            assert len(samples) == 1024 and len(policies) == 32
            mismatches = sum(r['requested_result_mismatch'] for r in policies);assert mismatches == (0 if mode else 20)
            tables['outcomes'].append(dict(arm=arm, mode=mode, busybox_groups=2, updates=16, lost_memory_updates=0 if mode else 8,
                                           requested_result_mismatches=mismatches, actual_split_requests=32, shared_alias_checks=16,
                                           private_cow_checks=16, timed_calls=1048576, refused_updates=8 if mode else 0,
                                           retained_split_checks=32 if mode else 0, fresh_split_checks=32 if mode else 0, errors=0))
            for version in ([1, 2] if mode else [0]):
                for shared in range(2):
                    for aligned in range(2):
                        values = [r['ns_per_call'] for r in samples if (r['version'], r['shared'], r['aligned']) == (version, shared, aligned)]
                        tables['costs'].append(dict(arm=arm, mode=mode, version=version, shared=shared, aligned=aligned, windows=len(values),
                                                    calls_per_window=1024, median_ns_per_call=statistics.median(values),
                                                    max_window_ns_per_call=max(values), extra_version_selection_instructions=0))
    for name, data in tables.items():
        with (a.out/('evolve-'+name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n');writer.writeheader();writer.writerows(data)
        assert (a.out/('evolve-'+name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
