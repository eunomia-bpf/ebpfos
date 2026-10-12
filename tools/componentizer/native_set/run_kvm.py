#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Load scoped native-set callers in KVM and retain compressed verifier evidence."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
import io

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--label', default='protocol')
    args = parser.parse_args()
    work, raw = args.work.resolve(), args.raw.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    fs = work / ('fs-' + args.label)
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (fs / directory).mkdir(parents=True, exist_ok=True)
    shutil.copyfile('/bin/busybox', fs / 'bin/busybox')
    (fs / 'bin/busybox').chmod(0o755)
    shutil.copyfile(work / 'protocol_load', fs / 'loader')
    (fs / 'loader').chmod(0o755)
    cases = json.loads((work / 'manifest.json').read_text())
    lines = ['#!/bin/busybox sh',
             '/bin/busybox mount -t devtmpfs devtmpfs /dev',
             '/bin/busybox mount -t proc proc /proc',
             '/bin/busybox mount -t sysfs sysfs /sys',
             '/bin/busybox uname -a',
             '/bin/busybox sha256sum /sys/kernel/btf/vmlinux',
             'failed=0', 'cd /']
    for case in cases:
        name = case['name']
        shutil.copyfile(work / (name + '.o'), fs / (name + '.o'))
        arguments = ['/loader', '/' + name + '.o', '/' + name,
                     case['expected'], case['diagnostic']]
        if case.get('mode') or case.get('authority'):
            arguments.append(case.get('mode', 'component'))
        if case.get('authority'):
            authority = work / case['authority']
            shutil.copyfile(authority, fs / authority.name)
            arguments.append('/' + authority.name)
        lines.append(shlex.join(arguments) + ' || failed=$((failed + 1))')
    lines += ['echo NATIVE_CONTROL_FAILURES=$failed',
              'echo NATIVE_CONTROL_DATA_BEGIN',
              '/bin/busybox tar -cf - *.json *.verifier | /bin/busybox gzip -c | /bin/busybox base64',
              'echo NATIVE_CONTROL_DATA_END', 'echo NATIVE_CONTROL_COMPLETE',
              '/bin/busybox sleep 1',
              '/bin/busybox poweroff -f']
    (fs / 'init').write_text('\n'.join(lines) + '\n')
    (fs / 'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                             cwd=fs, input=listing, capture_output=True, check=True).stdout
    initrd = work / (args.label + '.initramfs.gz')
    initrd.write_bytes(gzip.compress(archive, compresslevel=1))
    argv = ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
            '-m', '1024', '-kernel', str(args.image.resolve()), '-initrd', str(initrd),
            '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
            '-nographic', '-no-reboot']
    serial = raw / (args.label + '.serial.log')
    start = time.monotonic()
    with serial.open('w') as stream:
        guest = GuestProcess(argv, timeout=180, stdout=stream, stderr=subprocess.STDOUT)
        while guest.poll() is None:
            if 'NATIVE_CONTROL_COMPLETE' in serial.read_text():
                guest.shutdown()
                break
            time.sleep(.5)
    output = serial.read_text()
    complete = 'NATIVE_CONTROL_COMPLETE' in output
    identity = dict(argv=argv, image_sha256=digest(args.image),
                    loader_sha256=digest(work / 'protocol_load'),
                    objects={case['name']: digest(work / (case['name'] + '.o')) for case in cases},
                    authorities={case['authority']: digest(work / case['authority'])
                                 for case in cases if case.get('authority')},
                    elapsed_seconds=time.monotonic() - start, complete=complete,
                    guest_rc=guest.returncode, executed=False)
    with gzip.open(raw / (args.label + '.identity.json.gz'), 'wt') as stream:
        json.dump(identity, stream, indent=2)
    serial.with_suffix('.log.gz').write_bytes(gzip.compress(serial.read_bytes()))
    serial.unlink()
    print('\n'.join(line for line in output.splitlines()
                    if 'PASS rc=' in line or 'FAIL rc=' in line or 'NATIVE_CONTROL_' in line))
    if complete:
        data = output.split('NATIVE_CONTROL_DATA_BEGIN', 1)[1].split('NATIVE_CONTROL_DATA_END', 1)[0]
        payload = base64.b64decode(data)
        (raw / (args.label + '.verifiers.tar.gz')).write_bytes(payload)
        # A power-off notice corrupted an otherwise completed serial export.
        # Preserve the wire bytes and require the full gzip CRC and every log.
        unpacked = gzip.decompress(payload)
        with tarfile.open(fileobj=io.BytesIO(unpacked), mode='r:') as archive:
            members = set(archive.getnames())
        expected = {case['name'] + suffix for case in cases for suffix in ('.json', '.verifier')}
        if members != expected:
            raise SystemExit('incomplete verifier archive; compressed evidence retained')
    if not complete or 'NATIVE_CONTROL_FAILURES=0' not in output:
        raise SystemExit('incomplete or failed scoped load controls; compressed evidence retained')


if __name__ == '__main__':
    main()
