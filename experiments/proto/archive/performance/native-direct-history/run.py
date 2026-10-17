#!/usr/bin/env python3
"""Direct and indirect native loop calls after foreign-target history in stock Linux KVM."""
import argparse
import json
import math
import statistics
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
import run as wk

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / "tools"))
from kvm_guest import GuestProcess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = out / 'work'
    work.mkdir()

    def invoke(argv, name, **kwargs):
        rc, raw = wk.invoke(argv, out / (name + '.gz'), **kwargs)
        if rc:
            raise RuntimeError(raw)
        return raw

    invoke(['clang-18', '--version'], 'compiler')
    invoke(['clang-18', '-g', '-c', HERE / 'loops.S', '-o', work / 'loops.o'], 'loops-build')
    for name in ['loops.S', 'bench.cpp', 'targets.h']:
        wk.packed(out / (name + '.gz'), (HERE / name).read_bytes())
    wk.packed(out / 'loops.o.gz', (work / 'loops.o').read_bytes())
    invoke(['objdump', '-dr', work / 'loops.o'], 'loops-object-disassembly')
    invoke(['clang++-18', '-O2', '-static', HERE / 'bench.cpp', work / 'loops.o',
            '-o', work / 'bench'], 'harness')
    invoke(['objdump', '-d', '--demangle', work / 'bench'], 'harness-disassembly')
    symbols = invoke(['nm', '-S', '-n', work / 'bench'], 'symbols')
    addresses = {}
    for line in symbols.splitlines():
        fields = line.split()
        if len(fields) in (3, 4) and re.fullmatch(r'(?:scratch_ne|history_\d+)(?:_fill|_fold|_end)?|history_call|measured_(?:direct|indirect)(?:_loop)?', fields[-1]):
            addresses[fields[-1]] = int(fields[0], 16)
    invoke(['objdump', '-d', '--disassemble=scratch_ne', work / 'bench'], 'fixed-loop-disassembly')
    invoke(['objdump', '-d', '--disassemble=history_call', work / 'bench'], 'shared-jump-disassembly')
    for name in ['measured_direct', 'measured_indirect']:
        invoke(['objdump', '-d', '--disassemble=' + name, work / 'bench'], name + '-disassembly')
    wk.packed(out / 'bench.gz', (work / 'bench').read_bytes())
    fs = work / 'fs'
    for directory in ['bin', 'dev', 'proc']:
        (fs / directory).mkdir(parents=True)
    shutil.copy('/bin/busybox', fs / 'bin/busybox')
    shutil.copy(work / 'bench', fs / 'bench')
    (fs / 'init').write_text('''#!/bin/busybox sh
export PATH=/bin
/bin/busybox --install -s /bin
mount -t devtmpfs devtmpfs /dev
mount -t proc proc /proc
uname -a
cat /proc/cpuinfo
echo PROTO_OUTPUT_BEGIN
/bench
echo PROTO_RC=$?
echo PROTO_OUTPUT_END
echo PROTO_COMPLETE
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
    (fs / 'init').chmod(0o755)
    # Pack only the tiny generated guest root; the canonical image stays in place.
    proc = subprocess.run(['bash', '-o', 'pipefail', '-c', 'find . -print0 | cpio --null -o --format=newc | gzip -1'],
                          cwd=fs, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    (work / 'initramfs.gz').write_bytes(proc.stdout)
    wk.packed(out / 'initramfs-build.txt.gz', proc.stderr)
    argv = ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '1',
            '-m', '2048', '-kernel', str(wk.CANONICAL / 'image.bzImage'),
            '-initrd', str(work / 'initramfs.gz'), '-append',
            'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
            '-nographic', '-no-reboot']
    serial = work / 'serial.txt'
    with serial.open('wb') as stream:
        guest = GuestProcess(argv, stdout=stream, stderr=subprocess.STDOUT, timeout=120)
        deadline = time.monotonic() + 120
        try:
            while time.monotonic() < deadline:
                if 'PROTO_COMPLETE' in serial.read_text(errors='replace') or guest.poll() is not None:
                    break
                time.sleep(0.2)
        finally:
            guest.shutdown()
    raw = serial.read_text(errors='replace')
    wk.packed(out / 'kvm-serial.txt.gz', (json.dumps({'argv': argv, 'qemu_rc': guest.returncode}) + '\n' + raw).encode())
    if 'PROTO_COMPLETE' not in raw or 'PROTO_RC=0' not in raw or 'correct=1' not in raw:
        raise RuntimeError('guest incomplete or comparison failed: ' + raw[-2000:])
    output = raw.split('PROTO_OUTPUT_BEGIN', 1)[1].split('PROTO_OUTPUT_END', 1)[0]
    wk.packed(out / 'timing.txt.gz', output.encode())
    samples, placement, targets, ticks = {}, [], [], []
    for line in output.splitlines():
        if line.startswith('placement '):
            placement.append(dict(part.split('=', 1) for part in line.split()[1:]))
        if line.startswith('target '):
            targets.append(dict(part.split('=', 1) for part in line.split()[1:]))
        if not line.startswith('sample '):
            continue
        row = dict(part.split('=', 1) for part in line.split()[1:])
        key = (row['mode'], int(row['recovery']), int(row['targets']))
        ticks.append(int(row['ticks']))
        samples.setdefault(key, {}).setdefault(int(row['trial']), {})[row['kind']] = row
    if len(samples) != 40 or any(len(values) != 101 for values in samples.values()):
        raise RuntimeError('missing timing samples')
    if 'checked_inputs=66560 correct_histories=8080 correct_batches=8080 correct_recovery_batches=8080 measured_calls=16' not in output:
        raise RuntimeError('missing complete comparisons')
    rows = []
    for (mode, recovery, count), trials in sorted(samples.items()):
        entry = dict(mode=mode, recovery=recovery, targets=count)
        for kind in ['self', 'changed']:
            values = sorted(int(pair[kind]['ticks']) for pair in trials.values())
            entry[kind] = dict(median_ticks=values[50], q25=values[25], q75=values[75])
        differences = sorted(int(pair['changed']['ticks']) - int(pair['self']['ticks'])
                             for pair in trials.values())
        entry['paired_extra_ticks'] = dict(median=differences[50], q25=differences[25], q75=differences[75],
                                           per_call_median=differences[50] / 16)
        entry['trial_groups'] = []
        for low, high in [(0, 32), (33, 66), (67, 100)]:
            values = sorted(int(pair['changed']['ticks']) - int(pair['self']['ticks'])
                            for trial, pair in trials.items() if low <= trial <= high)
            entry['trial_groups'].append(dict(first=low, last=high, median=statistics.median(values),
                                              q25=values[len(values)//4], q75=values[3*len(values)//4]))
        rows.append(entry)
    summary = dict(timings=rows, placement=placement, targets=targets, addresses=addresses,
                   checked_inputs=66560, correct_histories=8080, correct_batches=8080,
                   correct_recovery_batches=8080, measured_calls=16, sample_ticks_gcd=math.gcd(*ticks),
                   unit='TSC ticks, not hardware CPU cycles')
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
