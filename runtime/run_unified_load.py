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
    parser.add_argument('--guest-timeout', type=float,
                        default=float(os.environ.get('UNIFIED_GUEST_TIMEOUT', 900)),
                        help='QEMU deadline in seconds')
    parser.add_argument('--guest-memory', default=os.environ.get('UNIFIED_GUEST_MEMORY', '3072'),
                        help='QEMU memory size passed to -m; no project maximum')
    parser.add_argument('--component', action='store_true',
                        help='load component FENTRY without the sleepable flag')
    parser.add_argument('--replay-guest', action='store_true',
                        help='decode an existing completed guest transcript without rebuilding or booting')
    parser.add_argument('--admitted', type=Path,
                        help='compose every accepted row from a completed matching-source load round')
    parser.add_argument('--entry-reports', type=Path, default=os.environ.get('UNIFIED_ENTRY_REPORTS'))
    parser.add_argument('--field-declarations', type=Path,
                        default=os.environ.get('UNIFIED_FIELD_DECLS'),
                        help='C++ emitted per-root field declarations, used before load')
    parser.add_argument('--workload-script', type=Path,
                        help='shell workload run identically before and after composition')
    parser.add_argument('--guest-program', type=Path, action='append', default=[],
                        help='static workload executable copied into /bin (repeatable)')
    args = parser.parse_args()
    if args.build is None or args.out is None:
        parser.error('--build and --out (or unified environment) are required')
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    with args.build.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    built = [row for row in rows if row['stage'] == 'built']
    candidates = built
    if args.admitted:
        with args.admitted.open() as stream:
            accepted_names = {row['function'] for row in csv.DictReader(stream, delimiter='\t')
                              if row['accepted'] == '1'}
        candidates = [row for row in built if row['function'] in accepted_names]
        if args.entry_reports is None:
            parser.error('composition requires --entry-reports')
    if args.replay_guest:
        record_guest(args, rows, built, candidates, work, out)
        return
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
    if args.field_declarations:
        if not args.field_declarations.is_dir():
            raise ValueError('field declaration directory is missing')
        (root / 'fields').mkdir()
        for row in candidates:
            declaration = args.field_declarations / (row['id'] + '.tsv')
            if declaration.is_file():
                shutil.copy2(declaration, root / 'fields' / declaration.name)
        shutil.copytree(root / 'fields', out / 'fields', dirs_exist_ok=True)
    with (root / 'cases').open('w') as cases:
        for row in candidates:
            os.link(row['object'], root / 'objects' / (row['id'] + '__unit__closure.o'))
            cases.write(row['id'] + '\n')
    if args.admitted:
        with (root / 'composition-manifest').open('w') as stream:
            for row in candidates:
                metadata = json.loads((args.entry_reports / (row['id'] + '-program-entry.json')).read_text())
                role = metadata[row['function']]['role']
                stream.write(f"{row['id']}\t{row['function']}\t{role}\n")
    shutil.copy2('/bin/busybox', root / 'bin/busybox')
    (root / 'bin/sh').symlink_to('busybox')
    (root / 'hello').write_text('hello from the initramfs\n')
    if args.workload_script:
        shutil.copy2(args.workload_script, root / 'workload')
        shutil.copy2(args.workload_script, out / 'workload.sh')
    for program in args.guest_program:
        target = root / 'bin' / program.name
        shutil.copy2(program, target)
        target.chmod(0o755)
    if args.component:
        (root / 'component-load').touch()
    shutil.copy2(ROOT / 'runtime/unified-load-init.sh', root / 'init')
    (root / 'init').chmod(0o755)
    loader = 'runtime/compose_admitted.c' if args.admitted else 'experiments/m2-busybox-set/stock-load.c'
    run(['gcc', '-O2', '-Wall', '-D__EXPORTED_HEADERS__', '-I', str(ROOT / 'kernel/include/uapi'),
         '-I', str(ROOT / 'kernel/tools/lib'), '-o', str(root / 'f-load'),
         str(ROOT / loader), str(args.libbpf.resolve()),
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
               '-smp', '4', '-m', args.guest_memory,
               '-kernel', str(image), '-initrd', str(initramfs),
               '-append', 'console=ttyS0 earlycon=uart,io,0x3f8,115200 '
                          'init=/init panic=-1 loglevel=4 nokaslr',
               '-nographic', '-no-reboot']
    (out / 'guest-command.json').write_text(json.dumps(command, indent=2) + '\n')
    with (out / 'guest-wire.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                timeout=args.guest_timeout)
    (out / 'qemu-exit.txt').write_text(str(result.returncode) + '\n')
    record_guest(args, rows, built, candidates, work, out)


def record_guest(args, rows, built, candidates, work, out):
    qemu_exit = int((out / 'qemu-exit.txt').read_text())
    sys.path.insert(0, str(ROOT / 'experiments/m2-busybox-set'))
    report = runpy.run_path(str(ROOT / 'experiments/m2-busybox-set/record-unified-round.py'))
    decoded, recovery = report['decode_console']((out / 'guest-wire.log').read_text())
    (out / 'guest.log').write_text(decoded)
    (out / 'console-recovery.json').write_text(json.dumps(recovery, indent=2) + '\n')
    if qemu_exit != 0 or 'F_GUEST_END' not in decoded:
        (out / 'failure-summary.json').write_text(json.dumps({
            'qemu_exit': qemu_exit, 'guest_begin': 'F_GUEST_BEGIN' in decoded,
            'guest_end': 'F_GUEST_END' in decoded, 'running': None,
            'compiled_calls': None, 'fallbacks': None}, indent=2) + '\n')
        raise RuntimeError('incomplete KVM load round')
    loads, pending = report['stock_verdicts'](candidates, decoded)
    with (out / 'stock-loads.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=('function', 'accepted', 'failure',
                                                    'diagnostic_kind', 'detail'), delimiter='\t')
        writer.writeheader()
        writer.writerows(loads)
    if pending:
        (out / 'pending.json').write_text(json.dumps(pending, indent=2) + '\n')
        raise RuntimeError('missing stock load verdicts')
    (out / 'pending.json').unlink(missing_ok=True)
    accepted = sum(row['accepted'] == '1' for row in loads)
    summary = {'cohort': len(rows), 'built': len(built), 'accepted': accepted,
               'load_attempted': len(candidates),
               'loaded': accepted, 'bound': 0, 'running': 0, 'exercised': 0,
               'compiled_calls': 0, 'fallbacks': 0,
               'typed_lease_present': 'UNIFIED_TYPED_LEASE present' in decoded,
               'native_control_equal': 'before=0 after=0 equality=0 bound=0' in decoded,
               'component': args.component,
               'note': 'Stock FENTRY load without attach. No native bindings installed; '
                       'zero bound calls/fallbacks and native control equality are not composed execution.'}
    if args.admitted:
        from guest_results import enabled_from_log
        enabled = enabled_from_log(decoded)
        prior = args.admitted.parent
        prior_loads = list(csv.DictReader(args.admitted.open(), delimiter='\t'))
        names = [row['function'] for row in rows]
        checkpoint, _ = report['stock_checkpoint'](report['build_outcomes'](rows), names, prior_loads,
                                                   (prior / 'guest.log').read_text())
        outcomes, measured = report['summarize'](checkpoint, names, decoded)
        with (out / 'composed-outcomes.tsv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=tuple(outcomes[0]), delimiter='\t')
            writer.writeheader()
            writer.writerows(outcomes)
        summary.update(bound=len(enabled), running=measured['running'],
                       exercised=measured['exercised'], compiled_calls=measured['compiled_calls'],
                       workload_ok=measured['workload_ok'],
                       clusters=measured['clusters'],
                       note='Exact admitted objects, native bindings emitted by LLVM.')
        # The reporter checks that this total equals its per-provider counters.
        import re
        summary['fallbacks'] = int(re.findall(r'(?m)^COMPOSED_RESULT .*?\bfallbacks=(\d+)', decoded)[-1])
        (out / 'composition-load-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (out / 'load-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)
    # Completed large transient images belong in the reused build directory.
    root = work / 'rootfs'
    if root.exists():
        shutil.rmtree(root)
    (work / 'initramfs.cpio.gz').unlink(missing_ok=True)


if __name__ == '__main__':
    main()
