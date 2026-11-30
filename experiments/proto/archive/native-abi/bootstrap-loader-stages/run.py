#!/usr/bin/env python3
"""Build one native boot control, then run only its tiny components in KVM."""
import argparse
import gzip
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location(
    'px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=ROOT /
                        '.build/p-rdmsr-admission-20261009/.config')
    parser.add_argument('--reuse-build', type=Path,
                        help='reuse only this prototype\'s own source/build scratch')
    parser.add_argument('--fd-before-initcalls', action='store_true',
                        help='negative control: publish through the unready inode path')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    # Build scratch stays available for diagnosis/retry, outside the source tree.
    # Only symlinks, a config and three small modified/generated files are made.
    work = args.reuse_build.resolve() if args.reuse_build else ROOT / '.build' / out.name
    if not args.reuse_build:
        work.mkdir(exist_ok=False)
    source = work / 'source'
    build = work / 'build'
    if not args.reuse_build:
        source.mkdir()
        build.mkdir()
    commands = []

    def write_overlay(path, text):
        if path.exists() and path.read_text() == text:
            return
        if path.is_symlink():
            path.unlink()
        path.write_text(text)

    def run(argv):
        argv = list(map(str, argv))
        commands.append(argv)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        with gzip.open(out / 'build.log.gz', 'ab') as log:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT)
            while chunk := process.stdout.read(65536):
                log.write(chunk)
            status = process.wait()
        if status:
            raise subprocess.CalledProcessError(status, argv)

    for entry in ([] if args.reuse_build else (ROOT / 'kernel').iterdir()):
        if entry.name == '.git':
            continue
        if entry.name in ('kernel', 'init'):
            target = source / entry.name
            target.mkdir()
            for child in entry.iterdir():
                (target / child.name).symlink_to(child, target_is_directory=child.is_dir())
        else:
            (source / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())

    header = []
    for name, flags in [('good', []), ('bad', ['-DBAD_POINTER'])]:
        obj = work / (name + '.o')
        binary = work / (name + '.bin')
        run(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', *flags,
             '-c', HERE / 'component.c', '-o', obj])
        run(['llvm-objcopy-18', '--dump-section', f'socket={binary}', obj])
        run(['llvm-objdump-18', '-d', obj])
        code = binary.read_bytes()
        header.append('static const unsigned char ' + name + '_code[] '
                      '__aligned(8) = {' + ','.join(hex(x) for x in code) + '};\n')
    write_overlay(source / 'kernel/component-bytes.h', ''.join(header))
    driver = source / 'kernel/px3_boot_probe.c'
    if driver.is_symlink():
        driver.unlink()
    driver.symlink_to(HERE / ('probe.c' if args.fd_before_initcalls else 'direct-probe.c'))
    makefile = source / 'kernel/Makefile'
    write_overlay(makefile, (ROOT / 'kernel/kernel/Makefile').read_text() +
                  '\nobj-y += px3_boot_probe.o\n')
    mainfile = source / 'init/main.c'
    original = (ROOT / 'kernel/init/main.c').read_text()
    needle = '\tsmp_prepare_cpus(setup_max_cpus);\n'
    if original.count(needle) != 1:
        raise RuntimeError('boot hook location changed')
    modified = original.replace(needle, needle +
        '\tpx3_boot_probe("pre_workqueues");\n')
    modified = modified.replace('static noinline void __init kernel_init_freeable(void);',
        'void __init px3_boot_probe(const char *stage);\n'
        'static noinline void __init kernel_init_freeable(void);')
    write_overlay(mainfile, modified)
    if not args.reuse_build:
        shutil.copy2(args.config, build / '.config')
        run([ROOT / 'kernel/scripts/config', '--file', build / '.config',
             '-d', 'EBPFOS', '-d', 'DEBUG_INFO_BTF',
             '--set-str', 'LOCALVERSION', '-px3-boot-stages'])
    make = ['make', '-s', '-C', source, 'O=' + str(build), 'LLVM=-18', '-j2']
    if not args.reuse_build:
        run([*make, 'olddefconfig'])
    (out / 'config.gz').write_bytes(gzip.compress((build / '.config').read_bytes()))
    run(['git', '-C', ROOT / 'kernel', 'rev-parse', 'HEAD'])
    run(['git', '-C', ROOT / 'kernel', 'diff'])
    run([*make, 'bzImage'])
    try:
        text = guest.linux_guest(out, build / 'arch/x86/boot/bzImage', {},
                                '/bin/busybox true', cpus=4,
                                append='loglevel=7 panic=1' if args.fd_before_initcalls
                                else 'loglevel=7')
    except RuntimeError:
        if not args.fd_before_initcalls:
            raise
        text = gzip.decompress((out / 'linux-console.log.gz').read_bytes()).decode()
        if not ('PX3_BOOT_BEGIN stage=pre_workqueues' in text and
                '__anon_inode_getfile' in text and 'Oops:' in text):
            raise
        (out / 'summary.json').write_text(json.dumps({
            'expected_anonymous_inode_fault': True,
            'stage': 'pre_workqueues'}, indent=2) + '\n')
        print('PX3_BOOT_FD negative control observed unready anonymous inode')
        return
    records = []
    for line in text.splitlines():
        if 'PX3_BOOT_RESULT ' in line:
            fields = dict(re.findall(r'(\w+)=([\w-]+)', line))
            records.append(fields)
    if [r['stage'] for r in records] != ['pre_workqueues', 'early', 'pure', 'core', 'late']:
        raise RuntimeError('incomplete boot stages')
    for record in records:
        if (record['error'] != '0' or record['value'] != '74565' or
            record['jited'] != '1' or record['verified'] != '2' or
            record['bad_error'] != '-13'):
            raise RuntimeError('loader/execution/negative control failed: ' + str(record))
    if not re.search(r'PX3_BOOT_FD stage=late fd=\d+ close=0', text):
        raise RuntimeError('late FD publication failed')
    (out / 'summary.json').write_text(json.dumps(records, indent=2) + '\n')
    print('PX3_BOOT_STAGES passed=5 scratch=' + str(work))


if __name__ == '__main__':
    main()
