#!/usr/bin/env python3
"""Native remote TLB invalidation completion control in a small Linux KVM guest."""
import argparse
import contextlib
import csv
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
spec = importlib.util.spec_from_file_location('px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def extract(out, text):
    fields = ['run', 'record', 'cpu', 'phase', 'calls', 'queued', 'pending_returns',
              'callbacks', 'callback_unlocked', 'callback_pending', 'callback_hard',
              'callback_irq_disabled', 'callback_context_changed', 'warm_errors',
              'pre_ack_errors', 'pre_read_a', 'pre_read_b', 'pre_write_a', 'pre_write_b',
              'post_read_errors', 'post_write_errors', 'context_changed', 'errors',
              'timeouts', 'early_read_a', 'early_read_b', 'early_write_a', 'early_write_b',
              'early_value', 'early_a', 'early_b', 'early_stale_reads', 'early_stale_writes', 'before', 'after', 'warm', 'pre_value', 'post_value', 'pre_a',
              'pre_b', 'post_a', 'post_b', 'address', 'pfn_a', 'pfn_b', 'original_pte',
              'b_pte', 'carrier_error', 'pairs', 'stale_reads', 'stale_writes',
              'failures', 'error', 'stage']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if not line.startswith('PX3_REMOTE_'):
                continue
            values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
            writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_REMOTE_'):].lower(), **values))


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
            if result.returncode:
                extract(out, f'PX3_REMOTE_BUILD_FAILURE error={result.returncode} stage={Path(argv[0]).name}')
            result.check_returncode()

        for name in ('probe.c', 'abi.h', 'Makefile'):
            shutil.copy2(HERE / name, module / name)
        run(['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(args.kernel.resolve()),
             'M=' + str(module), '-j2', 'modules'])
        (out / 'probe.ko.gz').write_bytes(gzip.compress((module / 'probe.ko').read_bytes()))
        run(['llvm-objdump-18', '-dr', module / 'probe.ko'])
        executable = work / 'control'
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             HERE / 'control.cpp', '-o', executable])
        (out / 'control.gz').write_bytes(gzip.compress(executable.read_bytes()))
        run(['clang++-18', '--version'])
        run(['gcc', '--version'])
        launch = ('/bin/busybox dmesg -n 1\n'
                  '/bin/busybox insmod /probe.ko && /control\n'
                  'run_status=$?\n/bin/busybox dmesg > /kernel.log\n'
                  'echo 0 > /proc/sys/kernel/printk\n'
                  '/bin/busybox test "$run_status" -eq 0')
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                text = guest.linux_guest(out, args.kernel.resolve() / 'arch/x86/boot/bzImage',
                                         {'probe.ko': module / 'probe.ko', 'control': executable},
                                         launch, cpus=4)
        finally:
            summary = out / 'linux-summary.txt'
            if summary.exists():
                summary.with_suffix('.txt.gz').write_bytes(gzip.compress(summary.read_bytes()))
                summary.unlink()
            console = out / 'linux-console.log.gz'
            if console.exists():
                extract(out, gzip.decompress(console.read_bytes()).decode(errors='replace'))
        done = re.search(r'PX3_REMOTE_DONE ([^\r\n]+)', text)
        if not done:
            raise RuntimeError('remote-TLB control did not complete')
        summary = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', done[1])}
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        if summary.get('calls') != 384 or summary.get('pairs') != 1152 or summary.get('failures') != 0:
            raise RuntimeError('access results, scopes or delivered counts differed')
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress((out / 'guest-logs.tar.gz').read_bytes()))) as archive:
            kernel_log = archive.extractfile('kernel.log').read().decode()
        if re.search(r'BUG:|WARNING:|Oops:|Kernel panic', kernel_log):
            raise RuntimeError('unexpected kernel failure')
        print('PX3_REMOTE_TLB ' + ' '.join(f'{key}={value}' for key, value in summary.items()))


if __name__ == '__main__':
    main()
