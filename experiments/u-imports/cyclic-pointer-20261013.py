#!/usr/bin/env python3
"""Source-checked cyclic pointer: scoped contracts and separate-native KVM."""
import gzip
import importlib.util
from pathlib import Path
import sys
import io
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('u_cyclic_pointer_runner',
    ROOT / 'experiments/u-imports/address-equality-20261012.py')
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)
runner.BUILD = ROOT / '.build/u-cyclic-pointer-origins/differential'
runner.RAW = ROOT / 'results/u-cyclic-pointer-origins-20261013'


def load_controls():
    build, raw = runner.BUILD, runner.RAW
    baseline = build / 'before-compiler'
    baseline.mkdir(exist_ok=True)
    # Freeze the old analysis without reading another lane's live edits.
    archive = subprocess.check_output(['git', 'archive', '7c3c9a798', 'tools/componentizer'])
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        files.extractall(baseline, filter='data')
    prepare = baseline / 'tests/typed-kernel-memory/image_nonnull_prepare.cpp'
    prepare.parent.mkdir(parents=True, exist_ok=True)
    prepare.write_bytes((ROOT / 'tests/typed-kernel-memory/image_nonnull_prepare.cpp').read_bytes())
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', 'core', 'analysis', 'irreader', 'bitwriter'], text=True).split()
    runner.command('before-prepare-build', ['clang++-18', *flags, '-std=c++17', '-O2',
        '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
        '-I', ROOT / 'kernel/tools/include/uapi', prepare, '-l:libbpf.so.1',
        '-o', build / 'before-prepare'])
    runner.command('before-inference', [build / 'before-prepare', build / 'ssa.bc',
        build / 'before-contract.bc', '0', '0'])
    runner.command('before-codegen', ['llc-18', '-mtriple=bpf', '-filetype=obj',
        build / 'before-contract.bc', '-o', build / 'before.o'])
    runner.command('global-controls-build', ['clang++-18', '-std=c++17', '-O2', '-static',
        '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
        '-I', ROOT / 'kernel/tools/include/uapi',
        ROOT / 'tests/typed-kernel-memory/global_untrusted_nonnull.cpp',
        ROOT / '.build/u-core-cpu/kernel-source/tools/lib/bpf/libbpf.a',
        '-lelf', '-lz', '-lzstd', '-o', build / 'global-controls'])
    spec = importlib.util.spec_from_file_location('u_cyclic_pointer_guests',
        ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    guests = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = guests
    spec.loader.exec_module(guests)
    guests.BUILD = build / 'load-guests'
    guests.BUILD.mkdir(exist_ok=True)
    guests.RAW = raw
    commands = '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n'
    for arm in ('before', 'after'):
        commands += '/execute /' + arm + '.o --load-only > ' + arm + '.txt 2> ' + arm + '.err\n' \
            'echo $? > ' + arm + '.rc\n/bin/busybox mv execute.verifier ' + arm + '.verifier\n'
    commands += '/global-controls > contracts.txt 2> contracts.err\necho $? > contracts.rc\n'
    outputs = guests.guest('cyclic-pointer-load-controls',
        ROOT / '.build/u-image-nonnull/image/arch/x86/boot/bzImage', commands,
        [(build / 'execute', 'execute'), (build / 'before.o', 'before.o'),
         (build / 'fixture.o', 'after.o'), (build / 'global-controls', 'global-controls')])
    for name, data in outputs.items():
        (raw / ('controls-' + name + '.gz')).write_bytes(gzip.compress(data))
    for name in ('before', 'after', 'contracts'):
        assert outputs[name + '.rc'].strip() == b'0', outputs.get(name + '.err')
    print(outputs['contracts.txt'].decode(), end='')


if __name__ == '__main__':
    runner.main('cyclic_pointer_source.c', 'cyclic-pointer',
        source_passes='mem2reg,simplifycfg',
        source_flags=('-Xclang', '-no-enable-noundef-analysis'))
    load_controls()
