#!/usr/bin/env python3
"""Nofault loads/stores across test-owned PTE changes and four-CPU INVLPG."""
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
        files = {'probe.ko': module / 'probe.ko'}
        obj = work / 'reader.o'
        run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
             '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'),
             '-c', HERE / 'component.c', '-o', obj])
        run(['llvm-objdump-18', '-dr', obj])
        (out / 'reader-object.o.gz').write_bytes(gzip.compress(obj.read_bytes()))
        files['reader.o'] = obj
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
                extract_saved(out)
        report(out, text)


def extract_saved(out):
    text = gzip.decompress((out / 'linux-console.log.gz').read_bytes()).decode(errors='replace')
    path = out / 'guest-logs.tar.gz'
    if path.exists():
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress(path.read_bytes()))) as logs:
            text += '\n' + logs.extractfile('kernel.log').read().decode(errors='replace')
    extract(out, text)


def extract(out, text):
    import csv
    fields = ['run', 'record', 'index', 'state', 'flushed', 'cpu', 'phase', 'calls',
              'errors', 'context_changed', 'hard', 'irq_disabled', 'before', 'after',
              'rcu', 'read_status', 'value', 'store_status', 'a', 'b', 'read_a',
              'read_b', 'read_faults', 'write_a', 'write_b', 'write_faults', 'stale_reads',
              'stale_writes', 'depth_error', 'rcu_error', 'status', 'error', 'insns',
              'jit_bytes', 'address', 'pte', 'mapped', 'wp', 'pfn_a', 'pfn_b', 'round',
              'misses', 'native_calls', 'compiled_calls', 'remote_ipi_calls', 'remote_calls', 'hard_calls', 'flush_calls',
              'helper_stale_reads', 'failures']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            marker = line.find('PX3_TLB_')
            if marker < 0:
                continue
            line = line[marker:]
            values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
            writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_TLB_'):].lower(), **values))


def report(out, text):
    archive = gzip.decompress((out / 'guest-logs.tar.gz').read_bytes())
    with tarfile.open(fileobj=io.BytesIO(archive)) as logs:
        diagnostics = {m.name: logs.extractfile(m).read().decode()
                       for m in logs if m.isfile()}
    for name in ('reader',):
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
    done = re.search(r'PX3_TLB_DONE ([^\r\n]+)', text)
    if not done:
        raise RuntimeError('mapping experiment did not complete')
    summary = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', done[1])}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    expected = dict(native_calls=1152, compiled_calls=1152, remote_calls=864,
                    flush_calls=324, failures=0)
    if any(summary.get(key) != value for key, value in expected.items()):
        raise RuntimeError('mapping data, scope or delivered counts differed')
    if re.search(r'BUG:|WARNING:|Oops:|Kernel panic', diagnostics['kernel.log']):
        raise RuntimeError('unexpected kernel failure')
    print('PX3_TLB_TRANSITIONS ' + ' '.join(f'{key}={value}' for key, value in summary.items()))


if __name__ == '__main__':
    main()
