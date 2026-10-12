#!/usr/bin/env python3
"""One UD2 family: separate native and compiled guests, task outcomes retained."""
import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from kvm_guest import GuestProcess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--plugin', type=Path, required=True)
parser.add_argument('--bindings-plugin', type=Path, required=True)
parser.add_argument('--kernel-build', type=Path, required=True)
parser.add_argument('--native-image', type=Path)
parser.add_argument('--libbpf', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--build', type=Path, required=True)
parser.add_argument('--reuse-native', action='store_true',
                    help='reuse the retained native oracle after an admission fix')
parser.add_argument('--load-only', action='store_true',
                    help='fixture-free scoped admission and terminal TEST_RUN refusal only')
args = parser.parse_args()
out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
build = args.build.resolve(); build.mkdir(parents=True, exist_ok=True)
image = args.kernel_build.resolve() / 'arch/x86/boot/bzImage'
btf = args.kernel_build.resolve() / 'vmlinux'
commands = []
prior_context = None
prefix = 'fixture-free-' if args.load_only else ''
if (args.reuse_native or args.load_only) and (out / 'commands.json').exists():
    commands = json.loads((out / 'commands.json').read_text())
if args.reuse_native:
    prior_context = json.loads((out / 'context.json').read_text())

def command(label, argv, **kwargs):
    argv = list(map(str, argv))
    commands.append(dict(label=label, argv=argv, **({'env': kwargs['env']} if 'env' in kwargs else {})))
    # Only explicit compiler environment overrides are stored, never inherited credentials.
    (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    environment = dict(os.environ, **kwargs.pop('env', {}))
    with (out / (prefix + label + '.log')).open('wb') as log:
        subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                       env=environment, check=True, **kwargs)

def guest(mode, kernel_image):
    fs = build / ('rootfs-' + mode)
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (fs / directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', fs / 'bin/busybox')
    shutil.copy2(build / 'runner', fs / 'run')
    if mode != 'native':
        shutil.copy2(build / 'closure.o', fs / 'closure.o')
    (fs / 'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/run ARG > /execution.log 2>&1
status=$?
echo EXECUTION_BEGIN
/bin/busybox gzip -c /execution.log | /bin/busybox base64
echo EXECUTION_END
if [ -f /verifier.log ]; then
 echo VERIFIER_BEGIN
 /bin/busybox gzip -c /verifier.log | /bin/busybox base64
 echo VERIFIER_END
fi
echo KERNEL_BEGIN
/bin/busybox dmesg | /bin/busybox gzip -c | /bin/busybox base64
echo KERNEL_END
echo TRAP_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
'''.replace('ARG', '--native' if mode == 'native' else '--load-only' if args.load_only else ''))
    (fs / 'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                             input=listing, cwd=fs, capture_output=True, check=True).stdout
    ramfs = build / (mode + '-initramfs.gz')
    ramfs.write_bytes(gzip.compress(archive, compresslevel=1))
    argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host',
        '-smp', '2', '-m', '1536', '-kernel', kernel_image, '-initrd', ramfs,
        '-append', 'console=ttyS0 loglevel=3 panic=-1 panic_on_oops=0 kunit.enable=0 init=/init',
        '-nographic', '-no-reboot']))
    commands.append(dict(label=mode + '-kvm', argv=argv))
    (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    path = out / (mode + '-kvm.log')
    with path.open('w') as log:
        process = GuestProcess(argv, timeout=300, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 300
            while process.poll() is None and time.monotonic() < deadline:
                if 'TRAP_RC=' in path.read_text():
                    process.shutdown()
                    break
                time.sleep(.2)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
    text = path.read_text()
    for kind in ('EXECUTION', 'VERIFIER', 'KERNEL'):
        if kind + '_END' in text:
            data = gzip.decompress(base64.b64decode(text.split(kind + '_BEGIN', 1)[1].split(kind + '_END', 1)[0]))
            (out / (mode + '-' + kind.lower() + '.log')).write_bytes(data)
    if 'TRAP_RC=0' not in text:
        raise RuntimeError(f'{mode} guest failed: {path}')
    return [list(map(int, line.split()[1:])) for line in
        (out / (mode + '-execution.log')).read_text().splitlines() if line.startswith('CASE ')]

try:
    for name in ('terminal_trap_context.h', 'terminal_trap_driver.c',
                 'terminal_trap_harness.c', 'terminal_trap_runner.c', 'terminal_trap_run.py',
                 'terminal_trap_image.py'):
        shutil.copy2(HERE / name, out / (prefix + name))
    command('driver', ['clang-18', '-target', 'x86_64-linux-gnu', '-O2', '-g',
        '-emit-llvm', '-c', HERE / 'terminal_trap_driver.c', '-o', build / 'driver.bc'])
    command('lift', ['opt-18', '-load-pass-plugin=' + str(args.bindings_plugin.resolve()),
        '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,verify',
        build / 'driver.bc', '-o', build / 'lifted.bc'], env={'EBPFOS_TYPE_BTF': str(btf)})
    command('codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        build / 'lifted.bc', '-o', build / 'closure.o'])
    command('runner', ['clang-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
        '-I', ROOT / 'kernel/tools/include', HERE / 'terminal_trap_runner.c',
        args.libbpf.resolve(), '-lelf', '-lz', '-lzstd', '-o', build / 'runner'])
    for name in ('driver.bc', 'lifted.bc', 'closure.o', 'runner'):
        shutil.copy2(build / name, out / (prefix + name))
    context = dict(artifacts={str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (image, btf, args.plugin.resolve(), args.bindings_plugin.resolve(),
                     build / 'closure.o', build / 'runner')},
        observable='safe-child exit; fatal-child wait status, trap #6, error 0; IP/flags retained separately',
        context='private test-only ioctl entry; normal BPF_PROG_TEST_RUN still refuses terminal programs',
        native_execution_context=prior_context if args.reuse_native else 'same recorded image')
    (out / (prefix + 'context.json')).write_text(json.dumps(context, indent=2) + '\n')
    if args.load_only:
        guest('fixture-free', image)
        if 'TRAP_LOAD_ONLY_DONE' not in (out / 'fixture-free-execution.log').read_text():
            raise RuntimeError('fixture-free loader did not complete')
        (out / 'fixture-free-summary.json').write_text(json.dumps(dict(admission=True,
            test_run_refused=True, executed_cases=0), indent=2) + '\n')
        print('TERMINAL_TRAP_LOAD_ONLY_PASS executed_cases=0')
    else:
        if args.reuse_native:
            native = [list(map(int, line.split()[1:])) for line in
                (out / 'native-execution.log').read_text().splitlines() if line.startswith('CASE ')]
        else:
            native = guest('native', args.native_image.resolve() if args.native_image else image)
        compiled = guest('bpf', image)
        if len(native) != 16 or len(compiled) != 16:
            raise RuntimeError('expected eight safe and eight terminal pairs')
        differences = [(left, right) for left, right in zip(native, compiled) if left[:7] != right[:7]]
        if differences:
            raise RuntimeError(f'UD2 family differences: {differences}')
        (out / 'summary.json').write_text(json.dumps(dict(paired_cases=16,
            terminal_pairs=8, safe_pairs=8, differences=0, native=native, bpf=compiled,
            limitations='actual trap runs use native Linux exception entry; compiled exception closure remains open'),
            indent=2) + '\n')
        print('TERMINAL_TRAP_PASS pairs=16 fatal_pairs=8 differences=0')
except BaseException as error:
    (out / (prefix + 'failure.json')).write_text(json.dumps(dict(error=str(error)), indent=2) + '\n')
    raise
