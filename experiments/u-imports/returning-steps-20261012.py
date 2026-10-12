#!/usr/bin/env python3
"""Two scoped loop failures and a separate-native completion control."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build/u-returning-steps'
RAW = ROOT / 'results/u-returning-steps-20261012'
PRODUCTS = ROOT / '.build/u-bitmap-word/products'
KERNEL = ROOT / '.build/u-image-nonnull/image'
SCOPES = [('find', '_find_next_bit', ROOT / '.build/u-loop-candidates/units/15259.bc'),
          ('pcpu', 'pcpu_next_md_free_region', ROOT / '.build/u-busybox-loop-source/units/11698.bc')]

def command(label, arguments, env=None):
    arguments = list(map(str, arguments))
    result = subprocess.run(arguments, capture_output=True, env=env)
    (RAW / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(
        dict(argv=arguments, rc=result.returncode)).encode() + b'\n' + result.stdout + result.stderr))
    result.check_returncode()
    return result.stdout

def guest(label, image, files, text):
    spec = importlib.util.spec_from_file_location('u_returning_guest', ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    helper = importlib.util.module_from_spec(spec); sys.modules[spec.name] = helper; spec.loader.exec_module(helper)
    helper.BUILD = BUILD / 'replay-guests'; helper.BUILD.mkdir(exist_ok=True); helper.RAW = RAW
    outputs = helper.guest(label, image, text, files)
    for name, data in outputs.items():
        (RAW / (label + '-' + name + '.gz')).write_bytes(gzip.compress(data))
    return outputs

def build():
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'irreader', 'bitwriter', 'transformutils', 'analysis'], text=True).split()
    command('product-build', ['clang++-18', '-O2', ROOT / 'tools/componentizer/whole_kernel/returning_steps.cpp',
        *flags, '-std=c++17', '-o', BUILD / 'returning-steps'])
    command('host-controls', ['python3', ROOT / 'tools/componentizer/whole_kernel/test_returning_steps.py',
        '--tool', BUILD / 'returning-steps', '--out', BUILD / 'controls-final'])

def prepare():
    # The shared complete-image batch belongs to WK. This reader/lowering
    # invocation has exactly two already-extracted source bodies.
    frozen = ROOT / '.build/u-cpu-pointer-stores/snapshot/experiments/wk-whole-kernel'
    sys.path.insert(0, str(frozen))
    spec = importlib.util.spec_from_file_location('u_returning_wk', frozen / 'run.py')
    wk = importlib.util.module_from_spec(spec); sys.modules[spec.name] = wk; spec.loader.exec_module(wk)
    wk.KERNEL_BUILD = KERNEL
    for label, _, source in SCOPES:
        directory = BUILD / label; directory.mkdir(exist_ok=True)
        stage, diagnostic, obj = wk.lower(PRODUCTS, source, directory, RAW / (label + '-lower'))
        assert obj, (stage, diagnostic)

def scope():
    env = os.environ.copy(); env['EBPFOS_TYPE_BTF'] = str(KERNEL / 'vmlinux')
    files = [(ROOT / '.build/u-log-quiet/loader', 'loader')]
    commands = ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys']
    for label, name, _ in SCOPES:
        directory = BUILD / label
        command(label + '-cut', [BUILD / 'returning-steps', '--input', directory / 'types.bc',
            '--function', name, '--quantum', 16, '--out', directory / 'steps-contracts.bc'])
        for which, root in [('step', name + '.step'), ('group', name + '.group')]:
            out = directory / (which + '-contracts'); out.mkdir(exist_ok=True)
            command(label + '-' + which + '-extract', ['llvm-extract-18', '--recursive', '--func=' + root,
                directory / 'steps-contracts.bc', '-o', out / 'unit.bc'])
            command(label + '-' + which + '-driver', [PRODUCTS / 'driver', '--input', out / 'unit.bc',
                '--entry', root, '--btf', KERNEL / 'vmlinux', '--out', out / 'driver.bc'], env)
            command(label + '-' + which + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                out / 'driver.bc', '-o', out / 'driver.o'])
            command(label + '-' + which + '-fields', [PRODUCTS / 'field-tool', '--input', out / 'driver.bc',
                '--btf', KERNEL / 'vmlinux', '--table', out / 'scalar', '--load-table', out / 'fields', '--report', out / 'sites'], env)
            item = label + '-' + which
            files.extend([(out / 'driver.o', item + '.o'), (out / 'fields', item + '.fields')])
            commands.append(f'/loader /{item}.o /output/{item} /{item}.fields > /output/{item}-load.log 2>&1')
    outputs = guest('scope-replay', KERNEL / 'arch/x86/boot/bzImage', files, '\n'.join(commands))
    for label, name, _ in SCOPES:
        for which in ('step', 'group'):
            item = label + '-' + which
            assert json.loads(outputs[item + '.json'])['rc'] == 0
            expected = "('__wk_btf_" + (name + '.' + which).encode().hex() + "') is safe"
            assert expected.encode() in outputs[item + '.verifier']

def differential():
    out = BUILD / 'differential'; out.mkdir(exist_ok=True)
    spec = importlib.util.spec_from_file_location('u_returning_fixture', ROOT / 'tools/componentizer/whole_kernel/test_returning_steps.py')
    fixture = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
    (out / 'source.c').write_text(fixture.SOURCE)
    command('diff-final-source', ['clang-18', '-O1', '-g', '-target', 'bpf', '-ffreestanding', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'source.bc'])
    current = out / 'source.bc'
    for name in ('scalar', 'nested', 'local'):
        after = out / (name + '-final.bc')
        command('diff-final-' + name, [BUILD / 'returning-steps', '--input', current, '--function', name,
            '--quantum', 16, '--out', after]); current = after
    command('diff-final-entry', ['clang-18', '-O2', '-g', '-target', 'bpf', '-emit-llvm', '-c',
        ROOT / 'tests/typed-kernel-memory/returning_loop_entry.c', '-o', out / 'entry-syscall.bc'])
    command('diff-final-link', ['llvm-link-18', current, out / 'entry-syscall.bc', '-o', out / 'linked-final.bc'])
    command('diff-final-prune', ['llvm-extract-18', '--recursive', '--func=returning_entry',
        '--glob=returning_license', '--glob=effects', '--glob=capture', '--glob=returning_input',
        out / 'linked-final.bc', '-o', out / 'program-final.bc'])
    command('diff-final-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'program-final.bc', '-o', out / 'program-final.o'])
    command('diff-native-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'native.bc'])
    command('diff-native-object', ['llc-18', '-filetype=obj', out / 'native.bc', '-o', out / 'native.o'])
    executor = ROOT / 'tests/typed-kernel-memory/returning_loop_execute.cpp'
    command('diff-native-executor', ['clang++-18', '-O2', '-static', '-DNATIVE', executor, out / 'native.o', '-o', out / 'native'])
    base = ROOT / '.build/u-core-cpu/kernel-source/tools'
    command('diff-bpf-executor', ['clang++-18', '-O2', '-static', '-I', base / 'lib', '-I', base / 'include',
        '-I', base / 'include/uapi', executor, base / 'lib/bpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', out / 'bpf-syscall'])
    records = {}
    for arm, image in [('native', Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                       ('bpf', KERNEL / 'arch/x86/boot/bzImage')]:
        files = [(out / ('native' if arm == 'native' else 'bpf-syscall'), 'executor')]
        if arm == 'bpf': files.append((out / 'program-final.o', 'program.o'))
        text = ('/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n' if arm == 'bpf' else '')
        outputs = guest('returning-final-' + arm, image, files, text + '/executor /program.o > /output/execute.log 2>&1\necho $? > /output/rc')
        print(arm, outputs['rc'], outputs['execute.log'][-500:], flush=True)
        assert outputs['rc'].strip() == b'0'
        records[arm] = [line for line in outputs['execute.log'].splitlines() if line.startswith(b'RESULT,')]
    assert len(records['native']) == len(records['bpf']) == 2048
    assert records['native'] == records['bpf']
    (RAW / 'differential.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=2048, differences=0, separate_native=True)).encode()))
    print('RETURNING_DIFFERENTIAL 2048 matches', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--phase', choices=['build', 'prepare', 'scope', 'differential'], required=True)
    args = parser.parse_args(); BUILD.mkdir(exist_ok=True); RAW.mkdir(exist_ok=True)
    globals()[args.phase]()
