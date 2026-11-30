#!/usr/bin/env python3
"""Nofault kernel stores and a deliberately unsuitable user-write control."""
import argparse
import contextlib
import gzip
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location(
    'px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = []
    with tempfile.TemporaryDirectory(prefix='build-', dir=out) as scratch:
        work = Path(scratch)
        module = work / 'module'
        module.mkdir()

        def run(argv):
            commands.append(list(map(str, argv)))
            (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
            result = subprocess.run(commands[-1], capture_output=True, timeout=150)
            with gzip.open(out / 'build.log.gz', 'ab') as log:
                log.write(result.stdout + result.stderr)
            result.check_returncode()

        for name in ('probe.c', 'abi.h', 'px3_trace.h', 'Makefile'):
            shutil.copy2(HERE / name, module / name)
        run(['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(args.kernel.resolve()),
             'M=' + str(module), '-j2', 'modules'])
        (out / 'probe.ko.gz').write_bytes(gzip.compress((module / 'probe.ko').read_bytes()))
        run(['llvm-objdump-18', '-dr', module / 'probe.ko'])
        run(['objdump', '-d', '--disassemble=copy_to_kernel_nofault',
             args.kernel.resolve() / 'vmlinux'])
        files = {'probe.ko': module / 'probe.ko'}
        for mode, length in [(1, 8)] + [(0, n) for n in (1, 2, 4, 8, 15, 24)]:
            name = 'typed-store' if mode else 'write-' + str(length)
            obj = work / (name + '.o')
            run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                 '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'),
                 '-DMODE=' + str(mode), '-DCOPY_SIZE=' + str(length), '-c', HERE / 'component.c', '-o', obj])
            run(['llvm-objdump-18', '-dr', obj])
            (out / (name + '-object.o.gz')).write_bytes(gzip.compress(obj.read_bytes()))
            files[name + '.o'] = obj
        executable = work / 'control'
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
             HERE / 'control.cpp', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', executable])
        files['control'] = executable
        run(['clang-18', '--version'])
        run(['gcc', '--version'])
        launch = ('/bin/busybox dmesg -n 1\n'
                  '/bin/busybox insmod /probe.ko && /control\n'
                  'run_status=$?\n/bin/busybox dmesg > /kernel.log\n'
                  'echo 0 > /proc/sys/kernel/printk\n'
                  '/bin/busybox test "$run_status" -eq 0')
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                text = guest.linux_guest(out, args.kernel.resolve() / 'arch/x86/boot/bzImage',
                                         files, launch, cpus=4)
        finally:
            summary = out / 'linux-summary.txt'
            if summary.exists():
                summary.with_suffix('.txt.gz').write_bytes(gzip.compress(summary.read_bytes()))
                summary.unlink()
            console = out / 'linux-console.log.gz'
            if console.exists():
                extract(out, gzip.decompress(console.read_bytes()).decode(errors='replace'))
        report(out, text)


def extract(out, text):
    import csv
    fields = ['run', 'record', 'length', 'kind', 'phase', 'writable', 'variant', 'prefix',
              'calls', 'faults', 'status', 'errors', 'load_context_changed',
              'entry_context_changed', 'hard', 'irq_disabled', 'before', 'after',
              'data_hex', 'compiled_data_hex', 'extra', 'depth_error', 'rcu_error', 'differs', 'error', 'insns',
              'jit_bytes', 'mapped', 'guard_unmapped', 'cpu', 'timeout',
              'entry_depth', 'exit_depth', 'misses', 'native_calls', 'compiled_calls',
              'timer_calls', 'native_faults', 'compiled_faults', 'differences',
              'partial_calls', 'prefix_bytes', 'partial_fault_bytes', 'helper_task_faults',
              'helper_interrupt_denied', 'failures']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if not line.startswith('PX3_STOREPREFIX_'):
                continue
            values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
            if 'data' in values:
                values['data_hex'] = values.pop('data')
            if 'compiled_data' in values:
                values['compiled_data_hex'] = values.pop('compiled_data')
            writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_STOREPREFIX_'):].lower(), **values))


def report(out, text):
    archive = gzip.decompress((out / 'guest-logs.tar.gz').read_bytes())
    with tarfile.open(fileobj=io.BytesIO(archive)) as logs:
        diagnostics = {m.name: logs.extractfile(m).read().decode()
                       for m in logs if m.isfile()}
    for length in (1, 2, 4, 8, 15, 24):
        name = 'write-' + str(length)
        machine = diagnostics[name + '-machine.log']
        for label, suffix in [('TRANSLATED', 'translated'), ('JIT', 'jit')]:
            match = re.search(r'^' + label + r' ([0-9a-f]+)$', machine, re.M)
            if not match:
                raise RuntimeError('missing admitted machine bytes: ' + name)
            data = bytes.fromhex(match[1])
            (out / (name + '-' + suffix + '.bin.gz')).write_bytes(gzip.compress(data))
            if suffix == 'jit':
                with tempfile.NamedTemporaryFile(prefix='jit-', dir=out) as binary:
                    binary.write(data)
                    binary.flush()
                    disassembly = subprocess.run(['objdump', '-D', '-b', 'binary', '-m',
                                                  'i386:x86-64', binary.name],
                                                 capture_output=True, check=True)
                    (out / (name + '-jit-disassembly.txt.gz')).write_bytes(
                        gzip.compress(disassembly.stdout + disassembly.stderr))
    done = re.search(r'PX3_STOREPREFIX_DONE ([^\r\n]+)', text)
    if not done:
        raise RuntimeError('copy experiment did not complete')
    summary = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', done[1])}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    expected = dict(native_calls=9600, compiled_calls=9600, timer_calls=4800,
                    native_faults=3456, partial_calls=1472, prefix_bytes=16768,
                    helper_task_faults=4800, helper_interrupt_denied=4800, failures=0)
    if any(summary.get(key) != value for key, value in expected.items()):
        raise RuntimeError('copy data, scope or delivered counts differed')
    if re.search(r'BUG:|WARNING:|Oops:|Kernel panic', diagnostics['kernel.log']):
        raise RuntimeError('unexpected kernel failure')
    print('PX3_STORE_PREFIX ' + ' '.join(f'{key}={value}' for key, value in summary.items()))


if __name__ == '__main__':
    main()
