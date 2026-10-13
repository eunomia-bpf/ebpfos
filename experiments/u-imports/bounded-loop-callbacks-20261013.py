#!/usr/bin/env python3
"""Selected native callers and synchronous source-bounded callbacks."""
import argparse
import gzip
import io
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build/u-bounded-callbacks'
RAW = ROOT / 'results/u-bounded-callbacks-20261013'
PRODUCTS = ROOT / '.build/wk-whole-kernel/20261013T025513Z'
KERNEL = Path('/var/tmp/sc-global-scalar-20261013-final-image')


def extract():
    (BUILD / 'source').mkdir(exist_ok=True)
    command('selected-source-extraction', [PRODUCTS / 'units', '--input',
        PRODUCTS / 'prepared/linked.bc', '--out', BUILD / 'source',
        '--select-function=i8042_wait_write', '--select-function=acpi_os_stall',
        '--select-function=find_oprom'])


def build():
    snapshot = BUILD / 'compiler'
    snapshot.mkdir(exist_ok=True)
    archive = subprocess.check_output(['git', 'archive', 'c6925b715', 'tools/componentizer'])
    with tarfile.open(fileobj=io.BytesIO(archive)) as saved:
        saved.extractall(snapshot, filter='data')
    for name in ('constant_loop_counts.cpp', 'bounded_loop_callbacks.h'):
        path = Path('tools/componentizer/idioms') / name
        (snapshot / path).write_bytes((ROOT / path).read_bytes())
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', 'all'], text=True).split()
    command('plugin-build-final', ['clang++-18', '-O2', '-shared', '-fPIC', *flags,
        '-std=c++17', snapshot / 'tools/componentizer/idioms/constant_loop_counts.cpp',
        '-o', BUILD / 'loop-counts.so'])


def command(label, argv, env=None):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, env=env)
    (RAW / (label + '.log.gz')).write_bytes(gzip.compress(
        json.dumps(dict(argv=argv, rc=result.returncode)).encode() + b'\n' + result.stdout + result.stderr))
    if result.returncode:
        raise RuntimeError(label + ': ' + result.stderr.decode(errors='replace')[-3000:])
    return result.stdout.decode(), result.stderr.decode()


def guest(label, image, files, commands):
    spec = importlib.util.spec_from_file_location('u_bounded_guest',
        ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    helper = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = helper
    spec.loader.exec_module(helper)
    helper.BUILD = BUILD / 'guests'
    helper.BUILD.mkdir(exist_ok=True)
    helper.RAW = RAW
    outputs = helper.guest(label, image, '\n'.join(commands), files)
    for name, data in outputs.items():
        (RAW / (label + '-' + name + '.gz')).write_bytes(gzip.compress(data))
    return outputs


def prepare():
    with gzip.open(ROOT / 'results/wk-20261013T025513Z/identity.json.gz', 'rt') as stream:
        identity = json.load(stream)
    env = {k: v for k, v in os.environ.items()
           if k not in ('EBPFOS_NATIVE_SET', 'EBPFOS_NATIVE_INLINE_IR')}
    env.update(EBPFOS_TYPE_BTF=str(KERNEL / 'vmlinux'),
               EBPFOS_NATIVE_SET=str(PRODUCTS / 'inputs/native-set.def'),
               EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',
               EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',
               P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
    stages = identity['lowering_stages']
    for index, name in [(19189, 'i8042_wait_write'), (15922, 'acpi_os_stall')]:
        current = BUILD / 'source' / (str(index) + '.bc')
        target = BUILD / name
        target.mkdir(exist_ok=True)
        native = target / 'native.bc'
        command(name + '-native', ['opt-18', '-load-pass-plugin=' + str(PRODUCTS / 'types.so'),
            '-passes=ebpfos-native-set,verify', current, '-o', native], env)
        current = native
        for stage, plugins, passes in stages:
            if stage == 'types': break
            output = target / (stage + '.bc')
            command(name + '-' + stage, ['opt-18',
                *['-load-pass-plugin=' + str(PRODUCTS / (p + '.so')) for p in plugins],
                '-passes=' + passes, current, '-o', output], env)
            current = output
        for arm in ('before', 'after'):
            selected = current
            if arm == 'after':
                selected = target / 'callback.bc'
                _, diagnostic = command(name + '-callback', ['opt-18',
                    '-load-pass-plugin=' + str(BUILD / 'loop-counts.so'),
                    '-passes=ebpfos-bounded-loop-callbacks,verify', current, '-o', selected], env)
                print(name, diagnostic.strip(), flush=True)
            unit = target / (arm + '-types.bc')
            for stage, plugins, passes in stages:
                if stage != 'types': continue
                command(name + '-' + arm + '-types', ['opt-18',
                    *['-load-pass-plugin=' + str(PRODUCTS / (p + '.so')) for p in plugins],
                    '-passes=' + passes, selected, '-o', unit], env)
            driver = target / (arm + '-driver.bc')
            command(name + '-' + arm + '-driver', [PRODUCTS / 'driver', '--input', unit,
                '--entry', name, '--btf', KERNEL / 'vmlinux', '--out', driver], env)
            command(name + '-' + arm + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                '-filetype=obj', driver, '-o', target / (arm + '.o')])
            command(name + '-' + arm + '-fields', [PRODUCTS / 'field-tool', '--input', driver,
                '--btf', KERNEL / 'vmlinux', '--table', target / (arm + '.scalar'),
                '--load-table', target / (arm + '.fields'), '--report', target / (arm + '.sites')], env)
        # Run the wired refinement recipe too. Other passes retain WK's frozen
        # implementations; only the new named pass comes from the extra plugin.
        sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
        from pipeline import optimizer_stages
        _, plugins, passes = optimizer_stages()[-1]
        wired = target / 'wired.bc'
        command(name + '-wired-refine', ['opt-18',
            *['-load-pass-plugin=' + str(PRODUCTS / (p + '.so')) for p in plugins],
            '-load-pass-plugin=' + str(BUILD / 'loop-counts.so'), '-passes=' + passes,
            target / 'memory-lowering.bc', '-o', wired], env)
        left, _ = command(name + '-direct-ir', ['llvm-dis-18', target / 'callback.bc', '-o', '-'])
        right, _ = command(name + '-wired-ir', ['llvm-dis-18', wired, '-o', '-'])
        if left.splitlines()[1:] != right.splitlines()[1:]:
            raise RuntimeError(name + ': wired recipe differs from the checked transformation')


def scope():
    files = [(ROOT / '.build/u-log-quiet/loader', 'loader')]
    commands = ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys']
    for name in ('i8042_wait_write', 'acpi_os_stall'):
        for arm in ('before', 'after'):
            key = name + '-' + arm
            target = BUILD / name
            files += [(target / (arm + '.o'), key + '.o'),
                      (target / (arm + '.fields'), key + '.fields')]
            commands.append('/loader /' + key + '.o /output/' + key + ' /' + key +
                            '.fields > /output/' + key + '.load.log 2>&1')
    outputs = guest('scoped-callers-static', KERNEL / 'arch/x86/boot/bzImage', files, commands)
    for name, data in outputs.items():
        if name.endswith('.json'): print(name, data.decode(), flush=True)


def differential_prepare():
    tests = ROOT / 'tests/typed-kernel-memory'
    command('fixture-source', ['clang-18', '-O2', '-g', '-fno-unroll-loops',
        '-emit-llvm', '-c', tests / 'bounded_loop_source.c', '-o', BUILD / 'fixture-original.bc'])
    _, diagnostic = command('fixture-lowering', ['opt-18',
        '-load-pass-plugin=' + str(BUILD / 'loop-counts.so'),
        '-passes=ebpfos-bounded-loop-callbacks,verify', BUILD / 'fixture-original.bc',
        '-o', BUILD / 'fixture-lowered.bc'])
    print(diagnostic, flush=True)
    command('fixture-entry', ['clang-18', '-O2', '-g', '-emit-llvm', '-c',
        tests / 'bounded_loop_entry.c', '-o', BUILD / 'fixture-entry.bc'])
    command('fixture-link', ['llvm-link-18', BUILD / 'fixture-lowered.bc',
        BUILD / 'fixture-entry.bc', '-o', BUILD / 'fixture-linked.bc'])
    command('fixture-private', ['opt-18', '-passes=internalize,verify',
        '-internalize-public-api-list=bounded_entry,bounded_input,bounded_license',
        BUILD / 'fixture-linked.bc', '-o', BUILD / 'fixture-bpf.bc'])
    command('fixture-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        BUILD / 'fixture-bpf.bc', '-o', BUILD / 'fixture-bpf.o'])
    command('fixture-native-object', ['clang-18', '-O2', '-c', BUILD / 'fixture-original.bc',
        '-o', BUILD / 'fixture-native.o'])
    source = ROOT / '.build/u-core-cpu/kernel-source'
    includes = ['-I' + str(source / 'tools/lib'), '-I' + str(source / 'tools/include'),
                '-I' + str(source / 'tools/include/uapi')]
    command('fixture-native-executor', ['clang++-18', '-O2', '-static', '-DNATIVE',
        tests / 'bounded_loop_execute.cpp', BUILD / 'fixture-native.o', '-o', BUILD / 'fixture-native'])
    command('fixture-bpf-executor', ['clang++-18', '-O2', '-static', *includes,
        tests / 'bounded_loop_execute.cpp', source / 'tools/lib/bpf/libbpf.a',
        '-lelf', '-lz', '-lzstd', '-o', BUILD / 'fixture-bpf'])


def native():
    outputs = guest('native-fixture-final', Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'),
        [(BUILD / 'fixture-native', 'execute')], ['/execute original > /output/records 2>&1',
                                                'echo $? > /output/rc'])
    print(outputs['rc'].decode(), outputs['records'].decode().splitlines()[-1], flush=True)


def bpf():
    outputs = guest('bpf-fixture-static', KERNEL / 'arch/x86/boot/bzImage',
        [(BUILD / 'fixture-bpf', 'execute'), (BUILD / 'fixture-bpf.o', 'program.o')],
        ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys',
         '/execute /program.o > /output/records 2>&1', 'echo $? > /output/rc'])
    native_records = gzip.decompress((RAW / 'native-fixture-final-records.gz').read_bytes())
    print(outputs['rc'].decode(), outputs['records'].decode().splitlines()[-1], flush=True)
    rows = lambda data: [line for line in data.splitlines()
                         if line.startswith((b'RESULT,', b'COMPLETED,'))]
    if (outputs['rc'].strip() != b'0' or len(rows(outputs['records'])) != 561 or
            rows(outputs['records']) != rows(native_records)):
        raise RuntimeError('source/native fixture comparison failed')


def btf_counterexample():
    old = BUILD / 'guests/bpf-fixture-btf-diagnostic-fs/program.o'
    outputs = guest('btf-parameters-counterexample', KERNEL / 'arch/x86/boot/bzImage',
        [(BUILD / 'fixture-bpf', 'execute'), (old, 'old.o')],
        ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys',
         '/execute /old.o > /output/records 2>&1', 'echo $? > /output/rc'])
    print(outputs['btf.log'].decode()[-1500:], flush=True)
    if outputs['rc'].strip() != b'3' or b'Invalid arg#1' not in outputs['btf.log']:
        raise RuntimeError('BTF counterexample did not reproduce')


if __name__ == '__main__':
    action = argparse.ArgumentParser()
    action.add_argument('action', choices=['extract', 'build', 'prepare', 'scope', 'differential_prepare', 'native', 'bpf', 'btf_counterexample'])
    args = action.parse_args()
    BUILD.mkdir(exist_ok=True)
    RAW.mkdir(exist_ok=True)
    globals()[args.action]()
