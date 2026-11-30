#!/usr/bin/env python3
"""Paired native call-shape control in one stock Linux KVM guest."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
import run as wk

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file()) / "tools"))
from kvm_guest import GuestProcess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = out / 'work'
    work.mkdir()

    def invoke(argv, name, **kwargs):
        rc, raw = wk.invoke(argv, out / (name + '.gz'), **kwargs)
        if rc:
            raise RuntimeError(raw)
        return raw

    invoke(['clang-18', '--version'], 'compiler')
    objects = []
    for name, targets, mode in [('direct', 2, 0), ('n2', 2, 2),
                                ('n8', 8, 2), ('n64', 64, 2)]:
        for kind in ['tail', 'call']:
            symbol = kind + '_' + name
            obj = work / (symbol + '.o')
            # Rename C identifiers before compilation, keeping both complete
            # native target sets in one binary. No bytecode is rewritten.
            defines = ['-Ddispatch_work=' + symbol]
            defines += [f'-Dtarget_{i}={symbol}_target_{i}' for i in range(targets)]
            argv = ['clang-18', '-O2', '-g', f'-DTARGETS={targets}', f'-DMODE={mode}']
            if kind == 'call':
                argv += ['-fno-optimize-sibling-calls']
            invoke(argv + defines + ['-c', HERE / '../../dispatch/closed-dispatch/work.c',
                                     '-o', obj], symbol + '-compile')
            disassembly = invoke(['llvm-objdump-18', '-dr', obj], symbol + '-disassembly')
            body = disassembly.split(f'<{symbol}>:', 1)[1]
            if kind == 'tail' and not re.search(r'\bjmpq?\b', body):
                raise RuntimeError('missing tail jump: ' + symbol)
            if kind == 'call' and not (re.search(r'\bcallq?\b', body) and
                                       re.search(r'\bretq?\b', body)):
                raise RuntimeError('missing call/return: ' + symbol)
            wk.packed(out / (symbol + '.o.gz'), obj.read_bytes())
            objects.append(obj)
    invoke(['clang++-18', '-O2', '-static', HERE / 'bench.cpp', *objects,
            '-o', work / 'bench'], 'harness')
    invoke(['llvm-objdump-18', '-d', '--demangle', work / 'bench'], 'harness-disassembly')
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
    rows = []
    pairs = {}
    for line in output.splitlines():
        if line.startswith('sample '):
            fields = dict(part.split('=', 1) for part in line.split()[1:])
            delta = (int(fields['cycles_call']) - int(fields['cycles_tail'])) / 4096
            pairs.setdefault(fields['name'], []).append(delta)
        if line.startswith('result '):
            rows.append(dict(part.split('=', 1) for part in line.split()[1:]))
    if len(rows) != 4:
        raise RuntimeError('missing timing rows')
    for row in rows:
        values = sorted(pairs[row['name']])
        row.update(paired_q25=values[25], paired_q75=values[75],
                   positive_pairs=sum(value > 0 for value in values))
    wk.packed(out / 'results.json.gz', json.dumps(rows, indent=2).encode())
    shutil.rmtree(work)
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
