"""Common initramfs and KVM launch support for kernel tests."""
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import time

from tools.kvm_guest import GuestProcess


def run(request, tmp_path, files, command):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or not image.is_file() or output is None:
        raise ValueError('guest tests require --kernel-image and --guest-results')
    raw = output / request.node.name.replace('[', '-').replace(']', '')
    raw.mkdir(parents=True, exist_ok=True)
    fs = tmp_path / 'root'
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (fs / directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', fs / 'bin/busybox')
    for name, path in files.items():
        shutil.copy2(path, fs / 'bin' / name)
    init = fs / 'init'
    init.write_text('#!/bin/busybox sh\n'
                    '/bin/busybox mount -t proc proc /proc\n'
                    '/bin/busybox mount -t devtmpfs devtmpfs /dev\n'
                    + command + '\nstatus=$?\necho GUEST_EXIT=$status\n'
                    '/bin/busybox poweroff -f\n')
    init.chmod(0o755)
    listing = b'\0'.join(str(p.relative_to(fs)).encode() for p in sorted(fs.rglob('*'))) + b'\0'
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                             cwd=fs, input=listing, capture_output=True, check=True).stdout
    initrd = tmp_path / 'initramfs.gz'
    initrd.write_bytes(gzip.compress(archive, compresslevel=1))
    argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host',
                         '-m', '512', '-smp', '1', '-kernel', image.resolve(),
                         '-initrd', initrd, '-append',
                         'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
                         '-nographic', '-no-reboot']))
    serial = raw / 'serial.log'
    with serial.open('w') as stream, GuestProcess(argv, timeout=120, stdout=stream,
                                                 stderr=subprocess.STDOUT) as process:
        deadline = time.monotonic() + 110
        while process.poll() is None and time.monotonic() < deadline:
            if 'GUEST_EXIT=' in serial.read_text():
                break
            time.sleep(.02)
        status = process.shutdown()
    text = serial.read_text()
    (raw / 'result.json').write_text(json.dumps(dict(argv=argv, rc=status,
        passed='GUEST_EXIT=0' in text.splitlines()), indent=2) + '\n')
    assert 'GUEST_EXIT=0' in text.splitlines(), text[-12000:]
    return text
