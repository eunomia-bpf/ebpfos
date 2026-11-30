#!/usr/bin/env python3
"""Source fault status and later store effects in one small KVM guest."""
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
        files = {'probe.ko': module / 'probe.ko'}
        for mode, name in enumerate(('status', 'admitted', 'zero', 'sentinel', 'unchanged')):
            obj = work / (name + '.o')
            run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                 '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'),
                 '-DMODE=' + str(mode), '-c', HERE / 'component.c', '-o', obj])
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
    fields = ['run', 'record', 'name', 'index', 'calls', 'writes', 'destination_hex', 'value_hex',
              'status', 'disagree', 'error', 'insns', 'jit_bytes', 'mapped',
              'guard_unmapped', 'native_failures', 'source_disagree', 'missed_stores',
              'extra_stores', 'unexpected']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if not line.startswith('PX3_STORE_'):
                continue
            values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
            if 'value' in values:
                values['value_hex'] = values.pop('value')
            if 'destination' in values:
                values['destination_hex'] = values.pop('destination')
            writer.writerow(dict(run=out.name, record=line.split()[0][10:].lower(), **values))


def report(out, text):
    archive = gzip.decompress((out / 'guest-logs.tar.gz').read_bytes())
    with tarfile.open(fileobj=io.BytesIO(archive)) as logs:
        diagnostics = {m.name: logs.extractfile(m).read().decode()
                       for m in logs if m.isfile()}
    for name in ('status', 'admitted', 'zero', 'sentinel', 'unchanged'):
        machine = diagnostics[name + '-machine.log']
        for label, suffix in [('TRANSLATED', 'translated'), ('JIT', 'jit')]:
            match = re.search(r'^' + label + r' ([0-9a-f]+)$', machine, re.M)
            if not match:
                raise RuntimeError('missing admitted machine bytes: ' + name)
            (out / (name + '-' + suffix + '.bin.gz')).write_bytes(
                gzip.compress(bytes.fromhex(match[1])))
    done = re.search(r'PX3_STORE_DONE calls=(\d+) source_disagree=(\d+) missed_stores=(\d+) extra_stores=(\d+) unexpected=(\d+)', text)
    if not done or done.groups() != ('3840', '1024', '384', '768', '0'):
        raise RuntimeError('conditional-store control differed from its stated contracts')
    if re.search(r'BUG:|WARNING:|Oops:|Kernel panic', diagnostics['kernel.log']):
        raise RuntimeError('unexpected kernel failure')
    (out / 'summary.json').write_text(json.dumps({
        'calls': int(done[1]), 'source_disagree': int(done[2]), 'missed_stores': int(done[3]),
        'extra_stores': int(done[4]), 'unexpected': int(done[5]),
        'scope': 'one explicit-status control and four deliberately wrong store protocols'
    }, indent=2) + '\n')
    print('PX3_FAULT_STORE calls=3840 source_disagree=1024 missed_stores=384 extra_stores=768 unexpected=0')


if __name__ == '__main__':
    main()
