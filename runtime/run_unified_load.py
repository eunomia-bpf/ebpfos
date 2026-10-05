#!/usr/bin/env python3
"""Load the exact emitted objects in KVM; generate no source, IR or ELF code."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(argv, log, **kwargs):
    with log.open('w') as stream:
        subprocess.run(argv, check=True, stdout=stream, stderr=subprocess.STDOUT, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--libbpf', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--build', type=Path, default=os.environ.get('UNIFIED_BUILD_TABLE'))
    parser.add_argument('--out', type=Path, default=os.environ.get('UNIFIED_OUT'))
    parser.add_argument('--object-archive', type=Path)
    parser.add_argument('--component', action='store_true',
                        help='load component FENTRY without the sleepable flag')
    args = parser.parse_args()
    if args.build is None or args.out is None:
        parser.error('--build and --out (or unified environment) are required')
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    with args.build.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    built = [row for row in rows if row['stage'] == 'built']
    # Restore a compressed completed build verbatim; never modify its ELF.
    object_archive = args.object_archive or Path(os.environ.get('UNIFIED_OBJECTS',
                                                   str(work / 'objects'))).parent / 'objects.tar.gz'
    if any(not Path(row['object']).exists() for row in built):
        run(['tar', '-xzf', str(object_archive.resolve()), '-C',
             str(Path(built[0]['object']).parent.parent)], out / 'restore.log')
    root = work / 'rootfs'
    if root.exists():
        shutil.rmtree(root)
    for directory in ('bin', 'dev', 'proc', 'sys', 'tmp', 'objects'):
        (root / directory).mkdir(parents=True, exist_ok=True)
    with (root / 'cases').open('w') as cases:
        for row in built:
            os.link(row['object'], root / 'objects' / (row['id'] + '__unit__closure.o'))
            cases.write(row['id'] + '\n')
    shutil.copy2('/bin/busybox', root / 'bin/busybox')
    (root / 'bin/sh').symlink_to('busybox')
    (root / 'hello').write_text('hello from the initramfs\n')
    if args.component:
        (root / 'component-load').touch()
    shutil.copy2(ROOT / 'runtime/unified-load-init.sh', root / 'init')
    (root / 'init').chmod(0o755)
    run(['gcc', '-O2', '-Wall', '-I', str(ROOT / 'kernel/tools/include/uapi'),
         '-I', str(ROOT / 'kernel/tools/lib'), '-o', str(root / 'f-load'),
         str(ROOT / 'experiments/m2-busybox-set/stock-load.c'), str(args.libbpf.resolve()),
         '-lelf', '-lz', '-lzstd'], out / 'loader-build.log')
    for line in subprocess.check_output(['ldd', str(root / 'f-load')], text=True).splitlines():
        for token in line.split():
            if token.startswith('/'):
                target = root / token.lstrip('/')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(token, target)
    image = args.image.resolve()
    (out / 'kernel-image.sha256').write_text(hashlib.sha256(image.read_bytes()).hexdigest() + '\n')
    (out / 'build.tsv').write_bytes(args.build.read_bytes())
    initramfs = work / 'initramfs.cpio.gz'
    with (out / 'cpio.log').open('w') as errors, initramfs.open('wb') as compressed:
        files = subprocess.check_output(['find', '.', '-print0'], cwd=root)
        archive = subprocess.Popen(['cpio', '--null', '-o', '-H', 'newc'], cwd=root,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
        gzip = subprocess.Popen(['gzip', '-1'], stdin=archive.stdout, stdout=compressed)
        archive.stdout.close()
        archive.communicate(files)
        if archive.returncode or gzip.wait():
            raise RuntimeError('initramfs construction failed')
    command = ['qemu-system-x86_64', '-enable-kvm', '-machine', 'q35', '-cpu', 'host',
               '-smp', '4', '-m', '3072',
               '-kernel', str(image), '-initrd', str(initramfs),
               '-append', 'console=ttyS0 init=/init panic=-1 quiet loglevel=0 nokaslr',
               '-nographic', '-no-reboot']
    (out / 'guest-command.json').write_text(json.dumps(command, indent=2) + '\n')
    with (out / 'guest-wire.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=900)
    (out / 'qemu-exit.txt').write_text(str(result.returncode) + '\n')
    sys.path.insert(0, str(ROOT / 'experiments/m2-busybox-set'))
    report = runpy.run_path(str(ROOT / 'experiments/m2-busybox-set/record-unified-round.py'))
    decoded, recovery = report['decode_console']((out / 'guest-wire.log').read_text())
    (out / 'guest.log').write_text(decoded)
    (out / 'console-recovery.json').write_text(json.dumps(recovery, indent=2) + '\n')
    if result.returncode != 0 or 'F_GUEST_END' not in decoded:
        raise RuntimeError('incomplete KVM load round')
    loads, pending = report['stock_verdicts'](rows, decoded)
    with (out / 'stock-loads.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=('function', 'accepted', 'failure',
                                                    'diagnostic_kind', 'detail'), delimiter='\t')
        writer.writeheader()
        writer.writerows(loads)
    if pending:
        (out / 'pending.json').write_text(json.dumps(pending, indent=2) + '\n')
        raise RuntimeError('missing stock load verdicts')
    accepted = sum(row['accepted'] == '1' for row in loads)
    summary = {'cohort': len(rows), 'built': len(built), 'accepted': accepted,
               'loaded': accepted, 'bound': 0, 'running': 0, 'exercised': 0,
               'compiled_calls': 0, 'fallbacks': 0,
               'typed_lease_present': 'UNIFIED_TYPED_LEASE present' in decoded,
               'native_control_equal': 'before=0 after=0 equality=0 bound=0' in decoded,
               'component': args.component,
               'note': 'Stock FENTRY load without attach. No native bindings installed; '
                       'zero bound calls/fallbacks and native control equality are not composed execution.'}
    (out / 'load-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)
    # Completed large transient images belong in the reused build directory.
    shutil.rmtree(root)
    initramfs.unlink()


if __name__ == '__main__':
    main()
