#!/usr/bin/env python3
"""Real-guest registration regression; no product code generation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'runtime'))
from resource_lock import shared_lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--candidate', action='store_true')
    args = parser.parse_args()
    image, work, out = args.image.resolve(), args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    rootfs = work / 'rootfs'
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (rootfs / directory).mkdir(parents=True, exist_ok=True)
    binary = rootfs / 'bin/probe'
    compile_command = ['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                       '-I', str(ROOT / 'kernel/tools/lib'), '-o', str(binary),
                       str(Path(__file__).with_name('probe-pushf-component.c')),
                       '-l:libbpf.so.1', '-lelf', '-lz']
    subprocess.run(compile_command, check=True)
    shutil.copyfile('/bin/busybox', rootfs / 'bin/busybox')
    for line in subprocess.check_output(['ldd', binary], text=True).splitlines():
        for item in line.split():
            if item.startswith('/'):
                target = rootfs / item.lstrip('/')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(item, target)
                break
    mode = 'candidate' if args.candidate else 'control'
    (rootfs / 'init').write_text('#!/bin/busybox sh\n'
        '/bin/busybox mount -t proc proc /proc\n'
        '/bin/busybox mount -t sysfs sysfs /sys\n'
        '/bin/busybox mount -t devtmpfs devtmpfs /dev\n'
        'echo PUSHF64_GUEST_BEGIN\n/bin/probe ' + mode + '\n'
        'echo PUSHF64_PROBE_RC=$?\necho PUSHF64_GUEST_END\n'
        '/bin/busybox reboot -f\n')
    (rootfs / 'init').chmod(0o755)
    # Files created by copyfile need their executable permissions restored.
    (rootfs / 'bin/busybox').chmod(0o755)
    for item in rootfs.rglob('*'):
        if item.is_file() and ('lib' in item.parts or item.name.startswith('ld-')):
            item.chmod(0o755)
    initramfs = work / 'initramfs.cpio.gz'
    with initramfs.open('wb') as target:
        subprocess.run(['bash', '-o', 'pipefail', '-c',
                        'find . -print0 | cpio --null -o -H newc | gzip -1'],
                       cwd=rootfs, stdout=target, check=True)
    command = ['timeout', '240', 'qemu-system-x86_64', '-enable-kvm',
               '-machine', 'q35', '-cpu', 'host', '-smp', '4', '-m', '2048',
               '-kernel', str(image), '-initrd', str(initramfs), '-append',
               'console=ttyS0 init=/init panic=-1', '-nographic', '-no-reboot']
    (out / 'commands.json').write_text(json.dumps([compile_command, command], indent=2)+'\n')
    (out / 'image.sha256').write_text(hashlib.file_digest(image.open('rb'), 'sha256').hexdigest()+'\n')
    with shared_lock('kvm'), (out / 'guest.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    text = (out / 'guest.log').read_text()
    (out / 'qemu-exit-code.txt').write_text(str(result.returncode)+'\n')
    assert result.returncode == 0, result.returncode
    assert 'PUSHF64_PROBE_RC=0' in text and 'PUSHF64_GUEST_END' in text
    assert 'PUSHF64_COMPONENT_RESULT=PASS' in text
    assert text.count('PUSHF64_JIT_HITS=1') == (3 if args.candidate else 1)
    print('PUSHF64 guest', mode, 'passed')


if __name__ == '__main__':
    main()
