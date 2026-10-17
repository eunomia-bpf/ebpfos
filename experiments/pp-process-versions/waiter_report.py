#!/usr/bin/env python3
"""Extract the constructor/rollback pair without historical raw dependencies."""
import argparse
from collections import Counter
import csv
import errno
import gzip
import hashlib
import io
import json
from pathlib import Path
import re


def read(root, name):
    return gzip.decompress((root / (name + '.gz')).read_bytes()).decode()


def rows(root, name, header=False):
    return list((csv.DictReader if header else csv.reader)(io.StringIO(read(root, name))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tables = {name: [] for name in ['waiters', 'objects', 'methods', 'outcomes',
                                   'shared-runtime', 'programs', 'lifetime', 'costs', 'images']}
    oracle = None
    method_oracle = None
    for arm in ['native', 'compiled']:
        root = args.run / arm
        for name in ['controller.rc', 'aligned.rc']:
            assert read(root, name).strip() == '0'
        assert read(root, 'clock-before').strip() == read(root, 'clock-after').strip() == 'tsc'
        records = rows(root, 'aligned.csv')
        assert not any('cost' in r[0] for r in records)
        assert ['factory-summary', arm, '2', '8', '96', '48', '48', '0', '0'] in records
        programs = {int(r[1]): int(r[2]) for r in records if r[0] == 'factory-loaded'}
        assert len(programs) == (2 if arm == 'compiled' else 0)
        for r in records:
            if r[0] == 'factory-loaded':
                tables['programs'].append(dict(arm=arm, version=r[1], program=r[2],
                                               verified_instructions=r[3], functions=r[4]))
            if r[0] == 'factory-lifetime':
                assert r[3] == r[4] and r[5] == '1'
                tables['lifetime'].append(dict(arm=arm, phase=r[1], program=r[2],
                                               present=r[3], expected=r[4], passed=r[5]))
        if arm == 'compiled':
            for program in programs.values():
                assert ['factory-lifetime', '5', str(program), '0', '0', '1'] in records
        for group in range(2):
            identity, = [r for r in records if r[:2] == ['factory-identity', str(group)]]
            assert identity[5:] == ['1000', '0']
            for phase in range(2):
                version = group + 1 if phase == 0 else 2 - group
                program = programs[version] if arm == 'compiled' else 0
                for flags in range(2):
                    key = list(map(str, [group, phase, flags]))
                    def one(tag):
                        item, = [r for r in records if r[0] == tag and r[1:4] == key]
                        return item
                    refusal = one('factory-waiter-partial-refusal')
                    contention = one('factory-waiter-contended')
                    restored = one('factory-waiter-restored')
                    update = one('factory-rollback-update')
                    assert refusal[4:] == ['-1', str(errno.ENOENT)]
                    assert contention[4:] == ['1']
                    assert list(map(int, restored[4:])) == [version, program, 1, 1, 1]
                    assert list(map(int, update[4:])) == [version, program, -1, errno.ENOENT, 1, 1, 1]
                    assert records.index(refusal) < records.index(contention) < records.index(restored) < records.index(update)
                    item = dict(arm=arm, group=group, phase=phase, flags=flags,
                                restored_version=version, program=program)
                    tables['waiters'].append(dict(**item, update_result=-1, error=errno.ENOENT,
                        owner_trylock_error=errno.EBUSY, callback_absent_before_rollback=1,
                        restored_selector_fdinfo=1, restored_flags=1, final_fd_count_unchanged=1))
                    for role in range(2):
                        obj, = [r for r in records if r[0] == 'factory-rollback-object' and r[1:5] == key + [str(role)]]
                        assert list(map(int, obj[5:])) == [version, program, program]
                        tables['objects'].append(dict(**item, origin='waiting-constructor' if role else 'existing',
                            split_program=program, remap_program=program, coherent=1))
        methods = []
        for r in records:
            tag = r[0]
            if tag == 'factory-policy':
                group, phase, obj, version, program, shared, kind = map(int, r[1:8])
                method, origin, result = 'split', 'ordinary', int(r[9])
                wanted = -errno.EINVAL if version == 2 and (not shared or kind == 0) else 0
            elif tag in ['factory-remap', 'factory-retained-remap']:
                group, phase, obj, version, program, shared, kind = map(int, r[1:8])
                method, origin, result = 'remap', tag.removeprefix('factory-'), int(r[8])
                wanted = -errno.EINVAL if version == 2 and not shared else 0
            elif tag == 'factory-rollback-policy':
                group, phase, flags, role, version, program, shared = map(int, r[1:8])
                method, result = r[8], int(r[9])
                obj, kind, origin = role, flags, 'waiting-constructor' if role else 'rollback-existing'
                wanted = -errno.EINVAL if version == 2 and (method == 'split' or not shared) else 0
            else:
                continue
            assert result == wanted and r[-1] == '1'
            item = dict(arm=arm, group=group, phase=phase, object=obj, version=version,
                        program=program, shared=shared, variant=kind, method=method, origin=origin,
                        result=result, passed=1)
            tables['methods'].append(item)
            methods.append(tuple(v for k, v in item.items() if k not in ['arm', 'program']))
        assert Counter(r[6] for r in methods) == Counter(split=128, remap=96)
        if method_oracle is None:
            method_oracle = sorted(methods)
        assert sorted(methods) == method_oracle
        summary = json.loads(read(root, 'summary.json'))
        total = 272 if arm == 'compiled' else 0
        assert summary['linked_in_place'] == summary['peak_active'] == summary['rolled_back'] == total
        assert summary['kernel_sched'] == (230 if arm == 'compiled' else 0)
        assert summary['errors'] == summary['load_failures'] == summary['cold_failures'] == summary['new_timing_samples'] == 0
        patches = rows(root, 'entry-bytes.csv', True)
        assert all(r['matched'] == '1' for r in patches)
        text = read(root, 'workload.log')
        blocks = list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n', text, re.S))
        assert blocks and all(m[4] == '0' for m in blocks)
        if oracle is None:
            oracle = blocks[0][3]
        assert all(m[3] == oracle for m in blocks)
        tables['shared-runtime'].append(dict(arm=arm, linked_in_place=total, kernel_sched=summary['kernel_sched'],
            rolled_back=summary['rolled_back'], entry_checks=len(patches), errors=0,
            complete_busybox_blocks=len(blocks), complete_bodies_equal_native=1, timing_samples=0))
        tables['outcomes'].append(dict(arm=arm, busybox_groups=2, contended_constructors=8,
            refused_updates=8, coherent_waiter_files=8, split_requests=128, remap_requests=96,
            method_errors=0, selector_or_flag_errors=0, descriptor_leaks_observed=0, timing_samples=0))
        tables['costs'].append(dict(arm=arm, method='split/remap', measured_calls=0,
            median_ns='', tail_ns='', scope='No timing study; ordinary call paths unchanged'))
        command = json.loads(read(args.run, arm + '-command.json'))
        tables['images'].append(dict(arm=arm, image_sha256=command['image_sha256'], cpus=4, memory_mib=2048,
            version=read(root, 'version').strip(), clock='tsc', workload_sha256=hashlib.sha256(oracle.encode()).hexdigest()))
    assert tables['images'][0]['image_sha256'] == tables['images'][1]['image_sha256']
    for name, data in tables.items():
        assert data, name
        with (args.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / (name + '.csv')).stat().st_size <= 1_000_000


if __name__ == '__main__':
    main()
