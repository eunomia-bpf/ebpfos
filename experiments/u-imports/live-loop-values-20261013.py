#!/usr/bin/env python3
"""Scoped live-value cuts, six priority implementations and native strings."""
import argparse
import gzip
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build/u-live-loop-values'
RAW = ROOT / 'results/u-live-loop-values-20261013'
KERNEL = ROOT / '.build/u-image-nonnull/image'
PRODUCTS = ROOT / '.build/u-private-loop-progress/products-after'
BASELINE = '2835370c5'


def command(label, argv, env=None):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, env=env)
    (RAW / (label + '.log.gz')).write_bytes(gzip.compress(
        json.dumps(dict(argv=argv, rc=result.returncode)).encode() + b'\n' + result.stdout + result.stderr))
    if result.returncode:
        raise RuntimeError(label + ': ' + result.stderr.decode(errors='replace')[-3000:])
    return result.stdout.decode()


def guest(label, image, files, commands):
    spec = importlib.util.spec_from_file_location('u_live_values_guest',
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
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', 'all'], text=True).split()
    archive = subprocess.check_output(['git', 'archive', BASELINE, 'tools/componentizer'])
    for arm in ('before', 'after'):
        source = BUILD / (arm + '-compiler')
        source.mkdir(exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(archive)) as saved:
            saved.extractall(source, filter='data')
        if arm == 'after':
            name = Path('tools/componentizer/idioms/returning_loop_steps.h')
            (source / name).write_bytes((ROOT / name).read_bytes())
        command(arm + '-tool-build', ['clang++-18', '-O2', *flags, '-std=c++17',
            source / 'tools/componentizer/whole_kernel/returning_steps.cpp',
            '-o', BUILD / (arm + '-tool')])
    env = os.environ.copy()
    env['EBPFOS_TYPE_BTF'] = str(KERNEL / 'vmlinux')
    for label, parent, child in [('find', 'find_next_clump8', '_find_next_bit'),
                                ('pcpu', 'pcpu_chunk_refresh_hint', 'pcpu_next_md_free_region')]:
        for arm in ('before', 'after'):
            out = BUILD / (arm + '-' + label)
            out.mkdir(exist_ok=True)
            print(command(arm + '-' + label + '-cut', [BUILD / (arm + '-tool'),
                '--input', ROOT / '.build/u-returning-calls' / label / 'types.bc',
                '--function', parent, '--callee', child, '--quantum', 16, '--out', out / 'steps.bc']), flush=True)
            for entry in (child + '.step', parent + '.step', parent + '.group'):
                target = out / entry
                target.mkdir(exist_ok=True)
                key = arm + '-' + label + '-' + entry
                command(key + '-extract', ['llvm-extract-18', '--recursive', '--func=' + entry,
                    out / 'steps.bc', '-o', target / 'unit.bc'])
                command(key + '-driver', [PRODUCTS / 'driver', '--input', target / 'unit.bc',
                    '--entry', entry, '--btf', KERNEL / 'vmlinux', '--out', target / 'driver.bc'], env)
                command(key + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    target / 'driver.bc', '-o', target / 'driver.o'])
                command(key + '-fields', [PRODUCTS / 'field-tool', '--input', target / 'driver.bc',
                    '--btf', KERNEL / 'vmlinux', '--table', target / 'scalar', '--load-table', target / 'fields',
                    '--report', target / 'sites'], env)
    for arm in ('before', 'after'):
        units = []
        for name in ('strnlen', 'strcmp'):
            source = ROOT / '.build/u-relative-cursors' / name / 'types.bc'
            target = BUILD / (arm + '-' + name + '.bc')
            print(command(arm + '-' + name + '-cut', [BUILD / (arm + '-tool'), '--input', source,
                '--function', name, '--quantum', 16, '--out', target]), flush=True)
            units.append(target)
        command(arm + '-strings-link', ['llvm-link-18', *units,
            ROOT / '.build/u-relative-cursors/entry.bc', '-o', BUILD / (arm + '-strings-linked.bc')])
        command(arm + '-strings-extract', ['llvm-extract-18', '--recursive', '--func=relative_cursor_entry',
            '--glob=relative_input', '--glob=relative_license', BUILD / (arm + '-strings-linked.bc'),
            '-o', BUILD / (arm + '-strings.bc')])
        command(arm + '-strings-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            BUILD / (arm + '-strings.bc'), '-o', BUILD / (arm + '-strings.o')])


def scope():
    files = [(ROOT / '.build/u-log-quiet/loader', 'loader')]
    commands = ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys']
    for label, parent, child in [('find', 'find_next_clump8', '_find_next_bit'),
                                ('pcpu', 'pcpu_chunk_refresh_hint', 'pcpu_next_md_free_region')]:
        for arm in ('before', 'after'):
            for entry in (child + '.step', parent + '.step', parent + '.group'):
                target = BUILD / (arm + '-' + label) / entry
                key = arm + '-' + label + '-' + entry
                files.extend([(target / 'driver.o', key + '.o'), (target / 'fields', key + '.fields')])
                commands.append('/loader /' + key + '.o /output/' + key + ' /' + key +
                                '.fields > /output/' + key + '-load.log 2>&1')
    outputs = guest('live-values-scope', KERNEL / 'arch/x86/boot/bzImage', files, commands)
    for name, data in outputs.items():
        if name.endswith('.json'):
            print(name, data.decode(), flush=True)


def differential(kind):
    image = Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if kind == 'native' else KERNEL / 'arch/x86/boot/bzImage'
    files = [(ROOT / '.build/u-relative-cursors' / kind, 'executor')]
    if kind == 'native':
        commands = ['/executor /unused > /output/execute.log 2>&1', 'echo $? > /output/rc']
    else:
        commands = ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys']
        for arm in ('before', 'after'):
            files.append((BUILD / (arm + '-strings.o'), arm + '.o'))
            commands.extend(['/executor /' + arm + '.o > /output/' + arm + '-execute.log 2>&1',
                'echo $? > /output/' + arm + '-rc',
                '/bin/busybox mv /output/verifier.log /output/' + arm + '-verifier.log'])
    outputs = guest('live-values-' + kind, image, files, commands)
    for arm in ('before', 'after') if kind == 'bpf' else ('',):
        prefix = arm + '-' if arm else ''
        print(kind, arm, outputs[prefix + 'rc'], outputs[prefix + 'execute.log'][-160:], flush=True)
        assert outputs[prefix + 'rc'].strip() == b'0'


def controls():
    for script in ('test_live_loop_values.py', 'test_returning_steps.py', 'test_returning_calls.py',
                   'test_relative_cursors.py', 'test_resume_null_checks.py', 'test_prefix_locals.py'):
        print(command(script, ['python3', ROOT / 'tools/componentizer/whole_kernel' / script,
            '--tool', BUILD / 'after-tool', '--out', BUILD / ('final-' + script.removesuffix('.py'))])[-600:], flush=True)


def bitmap_prepare():
    command('bitmap-entry', ['clang-18', '-target', 'bpf', '-fshort-wchar', '-O2', '-g',
        '-emit-llvm', '-c', ROOT / 'tests/typed-kernel-memory/live_bitmap_entry.c',
        '-o', BUILD / 'bitmap-entry.bc'])
    for arm in ('before', 'after'):
        command(arm + '-bitmap-cut', [BUILD / (arm + '-tool'), '--input',
            ROOT / '.build/u-returning-calls/find/types.bc', '--function', '_find_next_bit',
            '--quantum', 16, '--out', BUILD / (arm + '-bitmap-steps.bc')])
        command(arm + '-bitmap-link', ['llvm-link-18', BUILD / (arm + '-bitmap-steps.bc'),
            BUILD / 'bitmap-entry.bc', '-o', BUILD / (arm + '-bitmap-linked.bc')])
        command(arm + '-bitmap-extract', ['llvm-extract-18', '--recursive', '--func=bitmap_entry',
            '--glob=bitmap_input', '--glob=bitmap_license', BUILD / (arm + '-bitmap-linked.bc'),
            '-o', BUILD / (arm + '-bitmap.bc')])
        command(arm + '-bitmap-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            BUILD / (arm + '-bitmap.bc'), '-o', BUILD / (arm + '-bitmap.o')])
    # Reuse the selected original source body, never the canonical whole IR.
    command('bitmap-native-object', ['llc-18', '-filetype=obj',
        ROOT / '.build/u-loop-candidates/units/15259.bc', '-o', BUILD / 'bitmap-native-source.o'])
    command('bitmap-native-symbol', ['llvm-objcopy-18', '--redefine-sym',
        '_find_next_bit=__u_original_find', BUILD / 'bitmap-native-source.o',
        BUILD / 'bitmap-native-renamed.o'])
    executor = ROOT / 'tests/typed-kernel-memory/live_bitmap_execute.cpp'
    command('bitmap-native-executor', ['clang++-18', '-O2', '-static', '-DNATIVE',
        executor, BUILD / 'bitmap-native-renamed.o', '-o', BUILD / 'bitmap-native'])
    base = ROOT / '.build/u-core-cpu/kernel-source/tools'
    command('bitmap-bpf-executor', ['clang++-18', '-O2', '-static', '-I', base / 'lib',
        '-I', base / 'include', '-I', base / 'include/uapi', executor,
        base / 'lib/bpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', BUILD / 'bitmap-bpf'])


def bitmap_differential(kind):
    image = Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if kind == 'native' else KERNEL / 'arch/x86/boot/bzImage'
    files = [(BUILD / ('bitmap-' + kind), 'executor')]
    if kind == 'native':
        commands = ['/executor /unused > /output/execute.log 2>&1', 'echo $? > /output/rc']
    else:
        commands = ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys']
        for arm in ('before', 'after'):
            files.append((BUILD / (arm + '-bitmap.o'), arm + '.o'))
            commands.extend(['/executor /' + arm + '.o > /output/' + arm + '-execute.log 2>&1',
                'echo $? > /output/' + arm + '-rc',
                '/bin/busybox mv /output/verifier.log /output/' + arm + '-verifier.log'])
    outputs = guest('live-values-bitmap-' + kind, image, files, commands)
    for arm in ('before', 'after') if kind == 'bpf' else ('',):
        prefix = arm + '-' if arm else ''
        print('bitmap', kind, arm, outputs[prefix + 'rc'], outputs[prefix + 'execute.log'][-200:], flush=True)
        assert outputs[prefix + 'rc'].strip() == b'0'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=('prepare', 'scope', 'native', 'bpf', 'controls',
        'bitmap-prepare', 'bitmap-native', 'bitmap-bpf'))
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    RAW.mkdir(exist_ok=True)
    actions = {'prepare': prepare, 'scope': scope, 'controls': controls, 'bitmap-prepare': bitmap_prepare,
        'bitmap-native': lambda: bitmap_differential('native'), 'bitmap-bpf': lambda: bitmap_differential('bpf')}
    actions.get(args.phase, lambda: differential(args.phase))()
