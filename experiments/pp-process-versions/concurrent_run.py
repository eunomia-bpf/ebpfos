#!/usr/bin/env python3
"""Race shared-mm policy callers against rebinding using the retained RT image."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'runtime']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--mprotect-callers', action='store_true', help='use original Linux split callers at fresh pages')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, body):
        (out / (name + '.gz')).write_bytes(gzip.compress(body))

    try:
        for name in ['concurrent_run.py', 'rebind_worker.c', 'rebind.h', 'abi.h']:
            pack(name, (HERE / name).read_bytes())
        if a.mprotect_callers:
            pack('split_callers.h', (HERE / 'split_callers.h').read_bytes())
        files = {}
        for name in ['rt-control', 'worker', 'process-worker', 'shared-worker', 'file-worker',
                     'view-manager.o', 'deny.o', 'allow.o', 'helper.o', 'wrong-return.o']:
            files[name] = work / name
            files[name].write_bytes(gzip.decompress((a.runtime / (name + '.gz')).read_bytes()))
        command = ['gcc', '-O2', '-static', '-pthread',
                   '-DPP_SPLIT_REBIND' if a.mprotect_callers else '-DPP_CONCURRENT_REBIND',
                   str(HERE / 'rebind_worker.c'), '-o', str(work / 'rebind-worker')]
        r = subprocess.run(command, capture_output=True)
        pack('worker-build.log', json.dumps(dict(argv=command, rc=r.returncode)).encode() + b'\n' + r.stdout + r.stderr)
        r.check_returncode()
        pack('worker-compiler.txt', subprocess.check_output(['gcc', '--version']))
        files['rebind-worker'] = work / 'rebind-worker'
        for name, path in files.items():
            pack(name, path.read_bytes())
        # The exact kernel and existing RT manager/controller are reused. This
        # run changes only the worker, retaining the prior publication protocol.
        pack('context.json', json.dumps(dict(
            image=str(a.image.resolve()), image_sha256=hashlib.sha256(a.image.read_bytes()).hexdigest(),
            runtime=str(a.runtime), parent=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
            scope='two caller threads per BusyBox group; 256 shared-mm updates each; retained RT binary and kernel',
            callers='mprotect' if a.mprotect_callers else 'measurement ioctl')).encode())
        pack('call-prefix-comparison.json', gzip.decompress((a.runtime / 'call-prefix-comparison.json.gz').read_bytes()))
        sys.path.insert(0, str(ROOT / 'experiments/rt-live'))
        from component_run import guest
        for arm in ['native', 'compiled']:
            launch = ('/bin/busybox mkdir /file-store\n'
                      '/bin/busybox mount -t ramfs ramfs /file-store > /output/file-mount.log 2>&1\n'
                      'echo $? > /output/file-mount.rc\n')
            if a.mprotect_callers:
                launch += ('/bin/busybox dd if=/dev/zero of=/file-store/split-policy bs=1048576 count=8 > /output/split-init.log 2>&1\n'
                           'echo $? > /output/split-init.rc\n')
            launch += '/rt-control ' + arm + ' > /output/rt-control.log 2>&1\necho $? > /output/rt-control.rc\n'
            guest(work / 'guests', out, a.image.resolve(), files, launch, arm)
            for step in ['rt-control', 'control', 'shared', 'file', 'file-mount', 'rebind'] + (['split-init'] if a.mprotect_callers else []):
                code = gzip.decompress((out / arm / (step + '.rc.gz')).read_bytes()).strip()
                if code != b'0':
                    raise RuntimeError(arm + ' ' + step + ' rc=' + repr(code))
            print(arm + ' concurrent rebind KVM passed', flush=True)
    except BaseException:
        pack('failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
