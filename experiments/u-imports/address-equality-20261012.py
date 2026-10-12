#!/usr/bin/env python3
"""Focused original object address proof and separate-native KVM execution."""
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
BUILD = ROOT / '.build/u-address-equality'
RAW = ROOT / 'results/u-address-equality-20261012'
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


def command(name, arguments):
    arguments = list(map(str, arguments))
    result = subprocess.run(arguments, capture_output=True)
    (RAW / (name + '.log.gz')).write_bytes(gzip.compress(
        json.dumps(dict(argv=arguments, rc=result.returncode)).encode() + b'\n' +
        result.stdout + result.stderr))
    if result.returncode:
        raise RuntimeError(name + ': ' + result.stderr.decode(errors='replace')[-2000:])
    return result.stdout


def main(source_name='image_address_equality_source.c', label='address-equality', optimize=False,
         expected_arguments=1, return_only=False, source_passes='mem2reg', source_flags=(),
         execute_flags=()):
    BUILD.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / 'tests/typed-kernel-memory'
    source = fixture / source_name
    includes = ['-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                '-I', ROOT / 'kernel/tools/include/uapi']
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', 'core', 'analysis', 'irreader', 'bitwriter'], text=True).split()
    libs = [ROOT / '.build/u-core-cpu/kernel-source/tools/lib/bpf/libbpf.a',
            '-lelf', '-lz', '-lzstd']
    command('source-build', ['clang-18', '-target', 'bpf', '-DBPF', '-O1',
        '-Xclang', '-disable-llvm-passes', *source_flags, '-g', '-emit-llvm', '-c', source,
        '-o', BUILD / 'source.bc'])
    command('source-ssa', ['opt-18', '-passes=' + source_passes, BUILD / 'source.bc',
        '-o', BUILD / 'ssa.bc'])
    command('prepare-build', ['clang++-18', *flags, '-std=c++17', '-O2', *includes,
        fixture / 'image_nonnull_prepare.cpp', '-l:libbpf.so.1', '-o', BUILD / 'prepare'])
    command('prepare', [BUILD / 'prepare', BUILD / 'ssa.bc', BUILD / 'contract.bc', expected_arguments])
    generated = BUILD / 'contract.bc'
    if optimize:
        command('unoptimized-codegen', ['llc-18', '-mtriple=bpf', '-filetype=obj',
            generated, '-o', BUILD / 'unoptimized.o'])
        command('ordinary-optimization', ['opt-18', '-passes=default<O2>', generated,
            '-o', BUILD / 'optimized.bc'])
        generated = BUILD / 'optimized.bc'
    command('codegen', ['llc-18', '-mtriple=bpf', '-filetype=obj',
        generated, '-o', BUILD / 'fixture.o'])
    command('native-source-build', ['clang-18', '-O2', '-c', source, '-o', BUILD / 'native.o'])
    result_mode = ['-DRETURN_ONLY'] if optimize or return_only else []
    command('native-build', ['clang++-18', '-std=c++17', '-O2', '-static', '-DNATIVE',
        *result_mode, *execute_flags, fixture / 'image_nonnull_execute.cpp', BUILD / 'native.o', '-o', BUILD / 'native'])
    command('execute-build', ['clang++-18', '-std=c++17', '-O2', '-static', *includes,
        *result_mode, *execute_flags, fixture / 'image_nonnull_execute.cpp', *libs, '-o', BUILD / 'execute'])
    values = [0, 1, 2, 0x7fffffffffffffff, 0x8000000000000000, 0xffffffffffffffff]
    generator = random.Random(20261012)
    values += [generator.getrandbits(64) for _ in range(2048 - len(values))]
    (BUILD / 'inputs').write_bytes(b''.join(struct.pack('<QQ', value, 0) for value in values))
    spec = importlib.util.spec_from_file_location('u_equality_guest',
        ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    guests = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = guests
    spec.loader.exec_module(guests)
    guests.BUILD = BUILD / 'guests'
    guests.RAW = RAW
    guests.BUILD.mkdir(parents=True, exist_ok=True)
    image = ROOT / '.build/u-image-nonnull/image/arch/x86/boot/bzImage'
    native_image = CANONICAL / 'image.bzImage'
    native = guests.guest(label + '-native', native_image,
        '/native unused /inputs > /output/native.csv 2> /output/native.err\n'
        'echo $? > /output/native.rc', [(BUILD / 'native', 'native'), (BUILD / 'inputs', 'inputs')])
    controls = ''
    files = [(BUILD / 'execute', 'execute'), (BUILD / 'fixture.o', 'fixture.o'), (BUILD / 'inputs', 'inputs')]
    if optimize:
        files.append((BUILD / 'unoptimized.o', 'unoptimized.o'))
        controls = '/execute /unoptimized.o --load-only > unoptimized.txt 2> unoptimized.err\n' \
                   'echo $? > unoptimized.rc\n/bin/busybox mv execute.verifier unoptimized.verifier\n'
    candidate = guests.guest(label + '-candidate', image,
        '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
        'cd /output\n' + controls + '/execute /fixture.o /inputs > bpf.csv 2> bpf.err\necho $? > bpf.rc', files)
    if optimize and candidate['unoptimized.rc'].strip() != b'0':
        raise RuntimeError('before-opt load control failed; never executed')
    for output, name in [(native, 'native'), (candidate, 'bpf')]:
        if output[name + '.rc'].strip() != b'0':
            raise RuntimeError(name + ' failed: ' + output.get(name + '.err', b'').decode())
    if native['native.csv'] != candidate['bpf.csv']:
        raise RuntimeError('separate-native differential mismatch')
    print(label.upper().replace('-', '_') + '_DIFFERENTIAL matches=2048 separate_native=1')
    identities = {name: hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
        for name, path in [('candidate_image', image), ('native_image', native_image),
                           ('fixture', BUILD / 'fixture.o')]}
    (RAW / 'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities).encode()))
    (RAW / 'differential.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(matches=2048, separate_native=True)).encode()))
    for path in [Path(__file__), source, fixture / 'image_nonnull_prepare.cpp',
                 fixture / 'image_nonnull_execute.cpp']:
        (RAW / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))


if __name__ == '__main__':
    main()
