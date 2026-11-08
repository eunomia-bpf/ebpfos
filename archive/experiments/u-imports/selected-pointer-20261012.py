#!/usr/bin/env python3
"""One source-selected pointer, checked global call, separate native KVM oracle."""
import importlib.util
import gzip
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('u_selected_pointer_runner',
    ROOT / 'experiments/u-imports/address-equality-20261012.py')
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)
runner.BUILD = ROOT / '.build/u-selected-pointer-checks/differential'
runner.RAW = ROOT / 'results/u-selected-pointer-checks-20261012'

def load_controls():
    build, raw = runner.BUILD, runner.RAW
    runner.command('before-codegen', ['llc-18', '-mtriple=bpf', '-filetype=obj',
        build / 'ssa.bc', '-o', build / 'before.o'])
    runner.command('global-controls-build', ['clang++-18', '-std=c++17', '-O2', '-static',
        '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
        '-I', ROOT / 'kernel/tools/include/uapi',
        ROOT / 'tests/typed-kernel-memory/global_untrusted_nonnull.cpp',
        ROOT / '.build/u-core-cpu/kernel-source/tools/lib/bpf/libbpf.a',
        '-lelf', '-lz', '-lzstd', '-o', build / 'global-controls'])
    spec = importlib.util.spec_from_file_location('u_selected_pointer_guests',
        ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    guests = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = guests
    spec.loader.exec_module(guests)
    guests.BUILD = build / 'load-guests'
    guests.BUILD.mkdir(exist_ok=True)
    guests.RAW = raw
    command = '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n'
    for arm in ('before', 'after'):
        command += '/execute /' + arm + '.o --load-only > ' + arm + '.txt 2> ' + arm + '.err\n' \
            'echo $? > ' + arm + '.rc\n/bin/busybox mv execute.verifier ' + arm + '.verifier\n'
    image = ROOT / '.build/u-image-nonnull/image/arch/x86/boot/bzImage'
    pair = guests.guest('selected-pointer-load-pair', image, command, [
        (build / 'execute', 'execute'), (build / 'before.o', 'before.o'),
        (build / 'fixture.o', 'after.o')])
    # Primitive probe-only reads already admit; inference adds an actual
    # checked caller obligation, so neither load is a new compiler admission.
    assert pair['before.rc'].strip() == pair['after.rc'].strip() == b'0'
    contracts = guests.guest('selected-pointer-contracts', image,
        '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n'
        '/global-controls > summary.txt 2> summary.err\necho $? > summary.rc',
        [(build / 'global-controls', 'global-controls')])
    assert contracts['summary.rc'].strip() == b'0'
    for prefix, outputs in [('load-pair', pair), ('contracts', contracts)]:
        for name, data in outputs.items():
            (raw / (prefix + '-' + name + '.gz')).write_bytes(gzip.compress(data))


if __name__ == '__main__':
    runner.main('selected_pointer_source.c', 'selected-pointer',
        source_passes='mem2reg,simplifycfg',
        source_flags=('-Xclang', '-no-enable-noundef-analysis'),
        execute_flags=('-DSELECTED_POINTER',))
    load_controls()
