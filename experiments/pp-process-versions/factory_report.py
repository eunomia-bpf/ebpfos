#!/usr/bin/env python3
"""Extract file-construction policy binding, ordinary mmap and inherited leases."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
from file_report import read, rows
from field_report import decision


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--skip-initcalls', action='store_true', help='omit the historical factory refresh comparison')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pp-factory-report-') as temporary:
        subprocess.run([sys.executable, str(Path(__file__).with_name('fork_report.py')),
                        '--run', str(a.run), '--out', temporary, '--rebased'], check=True)
        for name in ['shared-runtime', 'reuse', 'call-path']:
            shutil.copyfile(Path(temporary)/(name+'.csv'), a.out/(name+'.csv'))
    inputs = json.loads(read(a.run, 'factory-inputs.json'))
    subprocess.run([sys.executable, str(Path(__file__).with_name('integrated_image_report.py')),
                    '--image-run', inputs['image_run'], '--rt-image', 'results/rt-export-symbol-20261016-01/execution-image/vmlinux',
                    '--rebase-run', str(a.run), '--out', str(a.out)], check=True)
    initcalls = []
    with tempfile.TemporaryDirectory(prefix='pp-factory-initcalls-') as temporary:
        image = Path(temporary)/'vmlinux'
        for stage, directory in ([] if a.skip_initcalls else [
                ('stopped', Path('results/pp-factory-image-20261016-03')), ('final', Path(inputs['image_run']))]):
            image.write_bytes(gzip.decompress((directory/'vmlinux.gz').read_bytes()))
            symbols = {}
            for line in subprocess.check_output(['llvm-nm-18', '-n', str(image)], text=True).splitlines():
                fields = line.split()
                if len(fields) == 3:
                    symbols[fields[2]] = int(fields[0], 16)
            names = [n for n in symbols if n.startswith('__initcall__') and n.endswith('_pp_init7')]
            name, = names
            address, start, end = symbols[name], symbols['__initcall7_start'], symbols['__initcall_end']
            inside = int(start <= address < end)
            assert inside == int(stage == 'final')
            initcalls.append(dict(stage=stage, raw=str(directory), symbol=name, address=hex(address),
                                  level_start=hex(start), level_end=hex(end), inside_initcall_range=inside))
    if initcalls:
        with (a.out/'initcall-binding.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(initcalls[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(initcalls)
    tables = {name: [] for name in ['identities', 'children', 'programs', 'controls', 'objects', 'checks',
                                  'samples', 'costs', 'lifetimes', 'busybox', 'outcomes', 'coexistence']}
    for arm in ['native', 'compiled']:
        records = rows(a.run/arm, 'aligned.csv')
        component=['factory-component','2'] in records
        assert not [r for r in records if r[0] in ['factory-worker-error', 'factory-control-error']]
        tags = {name: [r for r in records if r[0] == 'factory-'+name] for name in [
            'identity', 'spawn', 'control', 'created', 'policy', 'cost', 'child', 'worker', 'busybox', 'lifetime',
            'loaded', 'rendezvous', 'summary']}
        assert {n: len(tags[n]) for n in ['identity', 'spawn', 'control', 'created', 'policy', 'cost', 'child', 'worker', 'busybox', 'rendezvous']} == dict(
            identity=2, spawn=2, control=10, created=8, policy=96, cost=1536, child=2, worker=2, busybox=2, rendezvous=5)
        assert tags['summary'] == [['factory-summary', arm, '2', '8', '96', '48', '48', '1572864', '0']]
        programs = {}
        for r in tags['loaded']:
            version, identifier, processed, functions = map(int, r[1:])
            if component:
                assert version in [1,2] and functions==3 and processed>0
            else:
                assert (processed, functions) == ({1: 8, 2: 18, 3: 14}[version], 2)
            programs[version] = identifier
            tables['programs'].append(dict(arm=arm, version=version, program_id=identifier,
                                          processed_instructions=processed, functions=functions))
        assert len(programs) == ((2 if component else 3) if arm == 'compiled' else 0)
        inodes = set()
        for group in range(2):
            identity, = [r for r in tags['identity'] if r[1] == str(group)]
            spawn, = [r for r in tags['spawn'] if r[1] == str(group)]
            worker, = [r for r in tags['worker'] if r[1] == str(group)]
            child, = [r for r in tags['child'] if r[1] == str(group)]
            assert identity[2] == identity[4] == spawn[2] == worker[2] == child[3]
            assert identity[5:] == ['1000', '0'] and worker[3:] == ['0'] and child[4:] == ['16']
            tables['identities'].append(dict(arm=arm, group=group, pid=identity[2], parent_pid=identity[3],
                                             process_group=identity[4], uid=1000, effective_caps=0))
            tables['children'].append(dict(arm=arm, group=group, pid=child[2], parent_pid=child[3],
                                           inherited_mapping_ranges=16, only_vma_references_before_release=1))
            for test, error in enumerate([9, 22, 9, 95, 13]):
                r, = [r for r in tags['control'] if r[1:3] == list(map(str, [group, test]))]
                assert list(map(int, r[3:])) == [-1, error, 1]
                tables['controls'].append(dict(arm=arm, group=group, test=test, error=error, passed=1,
                                               readonly_write_error=9 if test == 4 else '', descriptor_cleanup=1))
            for obj in range(4):
                version = group+1 if obj != 2 else 2-group
                phase = [0, 1, 1, 2][obj]
                program = programs[version] if arm == 'compiled' else 0
                r, = [r for r in tags['created'] if r[1] == str(group) and r[3] == str(obj)]
                assert list(map(int, r[2:6])) == [phase, obj, version, program] and r[7:] == ['4', '0']
                inodes.add(r[6])
                tables['objects'].append(dict(arm=arm, group=group, family=obj, created_phase=phase, version=version,
                                             program_id=program, inode=r[6], mmap_ranges=4, post_mmap_binding_calls=0,
                                             origin=['local-before-update', 'same-file-after-update', 'new-file-after-update', 'peer-new-file'][obj]))
            for phase in range(4):
                for obj in range([1, 3, 4, 4][phase]):
                    version = group+1 if obj != 2 else 2-group
                    program = programs[version] if arm == 'compiled' else 0
                    for shared in range(2):
                        for aligned in range(2):
                            key = list(map(str, [group, phase, obj]))
                            r, = [r for r in tags['policy'] if r[1:4] == key and r[6:8] == list(map(str, [shared, aligned]))]
                            v, identifier, sh, al, address, result, passed = map(int, r[4:])
                            assert (v, identifier, sh, al, passed) == (version, program, shared, aligned, 1)
                            assert address % 65536 == (0 if aligned else 4096) and result == decision(version, shared, address)
                            tables['checks'].append(dict(arm=arm, group=group, phase=phase, family=obj, version=version,
                                                        program_id=program, shared=shared, aligned=aligned, address=address,
                                                        result=result, data_passed=1))
                            selected = [r for r in tags['cost'] if r[1:4] == key and r[6:8] == list(map(str, [shared, aligned]))]
                            assert len(selected) == 16 and {int(s[8]) for s in selected} == set(range(16))
                            values = []
                            for s in selected:
                                assert list(map(int, s[4:8])) == [version, program, shared, aligned]
                                window, calls, cycles, total, khz = map(int, s[8:])
                                assert calls == 1024 and total == 1024*result and khz > 0
                                value = cycles*1e6/calls/khz
                                values.append(value)
                                tables['samples'].append(dict(arm=arm, group=group, phase=phase, family=obj, version=version,
                                                             program_id=program, shared=shared, aligned=aligned, window=window,
                                                             calls=calls, cycles=cycles, tsc_khz=khz, ns_per_call=value))
                            tables['costs'].append(dict(arm=arm, group=group, phase=phase, family=obj, version=version,
                                                       program_id=program, shared=shared, aligned=aligned, windows=16,
                                                       calls_per_window=1024, median_ns_per_call=statistics.median(values),
                                                       max_window_ns_per_call=max(values), extra_version_selection_instructions=0))
            r, = [r for r in tags['busybox'] if r[1] == str(group)]
            assert int(r[2]) > 0 and r[3:] == ['4096', '1']
            tables['busybox'].append(dict(arm=arm, group=group, pid=r[2], applet='dd',
                                         inherited_peer_file_bytes=4096, data_passed=1))
        assert len(inodes) == 1
        assert len(tags['lifetime']) == ((10 if component else 15) if arm == 'compiled' else 0)
        for r in tags['lifetime']:
            phase, identifier, present, expected, passed = map(int, r[1:])
            assert phase in [0, 2, 3, 4, 5] and identifier in programs.values() and present == expected == int(phase != 5) and passed == 1
            tables['lifetimes'].append(dict(phase=phase, program_id=identifier, present=present, expected=expected, passed=passed))
        for phase in range(5):
            assert ['factory-rendezvous', str(phase), '2'] in tags['rendezvous']
            tables['coexistence'].append(dict(arm=arm, barrier=phase, groups=2,
                                              selected_group0=1 if phase == 0 else 2 if phase < 3 else '',
                                              selected_group1=2 if phase == 0 else 1 if phase < 3 else '',
                                              owners=['files-and-vmas', 'files-and-vmas', 'peer-files-and-vmas',
                                                      'vmas-only', 'forked-vmas-only'][phase]))
        tables['outcomes'].append(dict(arm=arm, groups=2, memory_policy_versions=2, mapping_families=8,
                                       mmap_ranges=32, real_split_requests=96, shared_alias_checks=48, private_cow_checks=48,
                                       readonly_controls=2, refused_constructors=8, busybox_dd_bytes=8192, timed_calls=1572864,
                                       post_mmap_attachment_calls=0, errors=0))
    for name, table in tables.items():
        with (a.out/('factory-'+name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(table)
        assert (a.out/('factory-'+name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
