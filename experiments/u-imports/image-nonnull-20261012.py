#!/usr/bin/env python3
"""Focused argument contracts and a separate-native KVM differential."""
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import random
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build/u-image-nonnull'
RAW = ROOT / 'results/u-image-nonnull-20261012'
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


def command(name, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True)
    (RAW / (name + '.log.gz')).write_bytes(gzip.compress(
        json.dumps(dict(argv=argv, rc=result.returncode)).encode() + b'\n' +
        result.stdout + result.stderr))
    if result.returncode:
        raise RuntimeError(name + ': ' + result.stderr.decode(errors='replace')[-2000:])
    return result.stdout


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / 'tests/typed-kernel-memory'
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', 'core', 'analysis', 'irreader', 'bitwriter'], text=True).split()
    includes = ['-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                '-I', ROOT / 'kernel/tools/include/uapi']
    libs = [ROOT / '.build/u-core-cpu/kernel-source/tools/lib/bpf/libbpf.a',
            '-lelf', '-lz', '-lzstd']
    command('matrix-build', ['clang++-18', '-std=c++17', '-O2', '-static', *includes,
        fixture / 'global_untrusted_nonnull.cpp', *libs, '-o', BUILD / 'matrix'])
    command('source-bpf-build', ['clang-18', '-target', 'bpf', '-DBPF', '-O2', '-g',
        '-emit-llvm', '-c', fixture / 'image_nonnull_source.c', '-o', BUILD / 'fixture.bc'])
    command('prepare-build', ['clang++-18', *flags, '-std=c++17', '-O2', *includes,
        fixture / 'image_nonnull_prepare.cpp', '-l:libbpf.so.1', '-o', BUILD / 'prepare-fixture'])
    command('prepare', [BUILD / 'prepare-fixture', BUILD / 'fixture.bc', BUILD / 'fixture-nonnull.bc'])
    command('source-bpf-codegen', ['llc-18', '-mtriple=bpf', '-filetype=obj',
        BUILD / 'fixture-nonnull.bc', '-o', BUILD / 'fixture.o'])
    command('source-native-build', ['clang-18', '-O2', '-c',
        fixture / 'image_nonnull_source.c', '-o', BUILD / 'native.o'])
    command('native-build', ['clang++-18', '-std=c++17', '-O2', '-static', '-DNATIVE',
        fixture / 'image_nonnull_execute.cpp', BUILD / 'native.o', '-o', BUILD / 'native'])
    command('execute-build', ['clang++-18', '-std=c++17', '-O2', '-static', *includes,
        fixture / 'image_nonnull_execute.cpp', *libs, '-o', BUILD / 'execute'])
    values = [0, 1, 2, 0x7fffffffffffffff, 0x8000000000000000, 0xffffffffffffffff]
    generator = random.Random(20261012)
    values += [generator.getrandbits(64) for _ in range(2048 - len(values))]
    (BUILD / 'inputs').write_bytes(b''.join(struct.pack('<QQ', value, 0) for value in values))
    spec = importlib.util.spec_from_file_location('u_nonnull_guest',
        ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    guests = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = guests
    spec.loader.exec_module(guests)
    guests.BUILD = BUILD / 'guests'
    guests.RAW = RAW
    guests.BUILD.mkdir(parents=True, exist_ok=True)
    native = guests.guest('nonnull-native', CANONICAL / 'image.bzImage',
        '/native unused /inputs > /output/native.csv 2> /output/native.err\n'
        'echo $? > /output/native.rc', [(BUILD / 'native', 'native'), (BUILD / 'inputs', 'inputs')])
    image = BUILD / 'image/arch/x86/boot/bzImage'
    candidate = guests.guest('nonnull-candidate-final', image,
        '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
        'cd /output\n/matrix > matrix.txt 2> matrix.err\necho $? > matrix.rc\n'
        '/execute /fixture.o /inputs > bpf.csv 2> bpf.err\necho $? > bpf.rc',
        [(BUILD / 'matrix', 'matrix'), (BUILD / 'execute', 'execute'),
         (BUILD / 'fixture.o', 'fixture.o'), (BUILD / 'inputs', 'inputs')])
    for output, name in [(native, 'native'), (candidate, 'matrix'), (candidate, 'bpf')]:
        if output[name + '.rc'].strip() != b'0':
            raise RuntimeError(name + ' failed: ' + output.get(name + '.err', b'').decode())
    if native['native.csv'] != candidate['bpf.csv']:
        raise RuntimeError('separate-native differential mismatch')
    print(candidate['matrix.txt'].decode(), end='')
    print('IMAGE_NONNULL_DIFFERENTIAL matches=2048 separate_native=1')
    identities = {name: hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
        for name, path in [('candidate_image', image),
            ('candidate_vmlinux', BUILD / 'image/vmlinux'),
            ('native_image', CANONICAL / 'image.bzImage'),
            ('fixture', BUILD / 'fixture.o')]}
    (RAW / 'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities).encode()))
    (RAW / 'differential.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(matches=2048, separate_native=True)).encode()))
    for path in [Path(__file__), fixture / 'image_nonnull_source.c',
        fixture / 'image_nonnull_prepare.cpp', fixture / 'image_nonnull_execute.cpp',
        fixture / 'global_untrusted_nonnull.cpp']:
        (RAW / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))


if __name__ == '__main__':
    main()
