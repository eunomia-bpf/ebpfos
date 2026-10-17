#!/usr/bin/env python3
"""Fixed native loop placement and backedge control in stock Linux KVM."""
import argparse
import json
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
    parser.add_argument('--global-targets', action='store_true',
                        help='retain exported-label near branches for the initial control')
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
    invoke(['clang-18', '-g', f'-DGLOBAL_TARGETS={int(args.global_targets)}', '-c', HERE / 'loops.S', '-o', work / 'loops.o'], 'loops-build')
    wk.packed(out / 'loops-source.S.gz', (HERE / 'loops.S').read_bytes())
    wk.packed(out / 'loops.o.gz', (work / 'loops.o').read_bytes())
    invoke(['objdump', '-dr', work / 'loops.o'], 'loops-object-disassembly')
    invoke(['clang++-18', '-O2', '-static', HERE / 'bench.cpp', work / 'loops.o',
            '-o', work / 'bench'], 'harness')
    invoke(['objdump', '-d', '--demangle', work / 'bench'], 'harness-disassembly')
    symbols = invoke(['nm', '-S', '-n', work / 'bench'], 'symbols')
    addresses = {}
    for line in symbols.splitlines():
        fields = line.split()
        if len(fields) in (3, 4) and re.fullmatch(r'(?:ne|exit)_p\d+(?:_fill|_fold|_end)?', fields[-1]):
            addresses[fields[-1]] = int(fields[0], 16)
    placement = {}
    for phase in range(0, 64, 4):
        for form in ['ne', 'exit']:
            name = f'{form}_p{phase}'
            fill, fold = addresses[name + '_fill'], addresses[name + '_fold']
            if fill % 64 != 0 or fold % 64 != phase:
                raise RuntimeError('unexpected actual loop placement: ' + name)
            placement[name] = dict(function_address=addresses[name], fill_address=fill,
                                   fold_address=fold, fold_mod_64=fold % 64,
                                   fold_bytes=addresses[name + '_end'] - fold)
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
    samples, pairs = {}, {}
    for line in output.splitlines():
        if not line.startswith('sample '):
            continue
        row = dict(part.split('=', 1) for part in line.split()[1:])
        key = (int(row['phase']), row['form'])
        samples.setdefault(key, []).append(row)
        pairs.setdefault(int(row['phase']), {}).setdefault(int(row['trial']), {})[
            row['form']] = int(row['cycles_entry'])
    if len(samples) != 32 or any(len(values) != 101 for values in samples.values()):
        raise RuntimeError('missing timing samples')
    if 'checked_inputs=32768 correct_batches=3232' not in output:
        raise RuntimeError('missing complete comparisons')
    rows = []
    for phase in range(0, 64, 4):
        entry = dict(phase=phase)
        for form in ['ne', 'exit']:
            values = sorted((int(row['cycles_entry']) - int(row['cycles_empty'])) / 4096
                            for row in samples[(phase, form)])
            ticks = sorted((int(row['ticks_entry']) - int(row['ticks_empty'])) / 4096
                           for row in samples[(phase, form)])
            entry[form] = dict(median=values[50], q25=values[25], q75=values[75],
                               tsc_ticks_median=ticks[50])
        differences = sorted((row['exit'] - row['ne']) / 4096 for row in pairs[phase].values())
        entry['paired_exit_extra_cycles'] = dict(median=differences[50], q25=differences[25],
                                                 q75=differences[75])
        rows.append(entry)
    summary = dict(timings=rows, placement=placement, checked_inputs=32768, correct_batches=3232)
    wk.packed(out / 'results.json.gz', json.dumps(summary, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
