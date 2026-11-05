#!/usr/bin/env python3
"""One canonical stock KVM control, not a whole-image runner."""
from functools import partial
from tools.common import run_logged
from tools import toolchain
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
from kvm_guest.command import qemu_command


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--canonical', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    args.build = args.build.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    fs = args.build / 'fs'
    fs.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv, cwd=ROOT):
        row = {'label': label, 'argv': list(map(str, argv)), 'cwd': str(cwd)}
        commands.append(row)
        with (args.out / (label + '.log')).open('wb') as log:
            result = subprocess.run(row['argv'], cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        row['returncode'] = result.returncode
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
    command = partial(run_logged, stream=True, commands=commands, rc_key='returncode', record_cwd=True, record_at='start', newline='\n')

    # Read the canonical BTF in place and extract only DATASEC-reachable types.
    command(['clang++-18', '-O2', '-static', toolchain.path('guest-tests-percpu-section-base-control.o'), args.canonical / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', fs / 'control'], args.out / ('build' + '.log'), record=args.out / 'commands.json', label='build', cwd=ROOT)
    command([fs / 'control', 'prepare', args.canonical.resolve() / 'vmlinux.btf'], args.out / ('prepare' + '.log'), record=args.out / 'commands.json', label='prepare', cwd=fs)
    for directory in ('bin', 'dev', 'proc'):
        (fs / directory).mkdir(exist_ok=True)
    shutil.copy2('/bin/busybox', fs / 'bin/busybox')
    (fs / 'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
echo CONTROL_CPUS=$(/bin/busybox nproc)
/control
status=$?
echo BTF_LOGS_BEGIN
/bin/busybox tar -cf - section.btf.log section-pointer.btf.log | /bin/busybox gzip -c | /bin/busybox base64
echo BTF_LOGS_END
echo CONTROL_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
    (fs / 'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
        cwd=fs, input=listing, capture_output=True, check=True).stdout
    initrd = args.build / 'initramfs.gz'
    initrd.write_bytes(gzip.compress(archive, compresslevel=1))
    image = args.canonical.resolve() / 'image.bzImage'
    argv = qemu_command(image, initrd)
    row = {'label': 'kvm', 'argv': argv}
    commands.append(row)
    serial = args.out / 'serial.log'
    with serial.open('w') as log:
        process = GuestProcess(argv, timeout=180, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 180
        try:
            while process.poll() is None and time.monotonic() < deadline:
                if 'CONTROL_RC=' in serial.read_text():
                    break
                time.sleep(.5)
        finally:
            process.shutdown()
    row['returncode'] = process.returncode
    (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    text = serial.read_text()
    verdict = [line for line in text.splitlines() if line.startswith('CONTROL_COMPLETE ')]
    if 'CONTROL_RC=0' not in text or not verdict or 'CONTROL_CPUS=4' not in text:
        raise RuntimeError('Incomplete control; see serial.log')
    results = dict(part.split('=', 1) for part in verdict[-1].split()[1:])
    summary = {'canonical': str(args.canonical.resolve()),
        'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
        'source_sha256': hashlib.sha256((ROOT / 'tests/percpu-section-base/control.cpp').read_bytes()).hexdigest(),
        'vcpus': 4, 'limits_changed': False, 'control': results,
        'typed_base_read_write_admitted': False if results['typed_base'] == '0' else None,
        'typed_base_program_attempted': False,
        'scope': 'BTF DATASEC pointer producer type; existing this_cpu_off slot read, write and delta arithmetic; load only'}
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
