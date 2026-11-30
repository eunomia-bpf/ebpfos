#!/usr/bin/env python3
"""Small syscall user-memory control; all execution takes place in KVM."""
import argparse
import gzip
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tempfile
import tarfile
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
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = []
    with tempfile.TemporaryDirectory(prefix='build-', dir=out) as scratch:
        work = Path(scratch)
        module = work / 'module'
        module.mkdir()

        def run(argv):
            commands.append(list(map(str, argv)))
            (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
            result = subprocess.run(commands[-1], capture_output=True, timeout=150)
            with gzip.open(out / 'build.log.gz', 'ab') as log:
                log.write(result.stdout + result.stderr)
            result.check_returncode()
            return result.stdout

        for name in ('probe.c', 'abi.h', 'Makefile'):
            shutil.copy2(HERE / name, module / name)
        run(['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(args.kernel.resolve()),
             'M=' + str(module), '-j2', 'modules'])
        files = {'probe.ko': module / 'probe.ko'}
        for name, flags in [('faulting', []), ('nofault', ['-DNOFAULT']),
                            ('direct', ['-DDIRECT']), ('nonsleep', ['-DNONSLEEP'])]:
            obj = work / (name + '.o')
            run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                 '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'),
                 *flags, '-c', HERE / 'component.c', '-o', obj])
            run(['llvm-objdump-18', '-d', obj])
            files[name + '.o'] = obj
        executable = work / 'control'
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
             HERE / 'control.cpp',
             '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', executable])
        files['control'] = executable
        run(['clang-18', '--version'])
        run(['g++', '--version'])
        text = guest.linux_guest(out, args.kernel.resolve() / 'arch/x86/boot/bzImage',
                                files, '/bin/busybox dmesg -n 1\n'
                                '/bin/busybox insmod /probe.ko && /control')
        # Printk corrupted this archive in run -02. Check compressed integrity
        # and retain the real diagnostics behind the two negative admissions.
        archive = gzip.decompress((out / 'guest-logs.tar.gz').read_bytes())
        with tarfile.open(fileobj=io.BytesIO(archive)) as logs:
            diagnostics = {member.name: logs.extractfile(member).read().decode()
                           for member in logs if member.isfile()}
        if ("invalid mem access 'scalar'" not in diagnostics['direct.log'] or
            'sleepable helper bpf_copy_from_user#148 in non-sleepable prog'
                not in diagnostics['nonsleep.log']):
            raise RuntimeError('negative verifier diagnostic differs; inspect raw logs')
        done = re.search(r'PX3_USER_DONE cases=(\d+) expected_prefix_differences=(\d+) failures=(\d+)', text)
        if not done or done.groups() != ('48', '7', '0'):
            raise RuntimeError('user-memory cases did not complete as expected')
        programs = [dict(re.findall(r'(\w+)=([\w-]+)', line))
                    for line in text.splitlines() if 'PX3_USER_PROGRAM ' in line]
        (out / 'summary.json').write_text(json.dumps({
            'cases': int(done[1]), 'expected_prefix_differences': int(done[2]),
            'failures': int(done[3]), 'programs': programs,
            'scope': 'native ioctl carrier and stock helper contracts; no compiled Linux user-copy closure'
        }, indent=2) + '\n')


if __name__ == '__main__':
    main()
