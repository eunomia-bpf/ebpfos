#!/usr/bin/env python3
"""Small native KVM probe runner. Never copies the existing kernel image."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--probe', type=Path, default=Path(__file__).resolve().parent)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--kernel', type=Path, default=ROOT/'.build/kvm-test-kernel-x86_64')
    p.add_argument('--native', action='store_true')
    p.add_argument('--btf', action='store_true')
    args = p.parse_args()
    probe, out, kernel = args.probe.resolve(), args.out.resolve(), args.kernel.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = []
    def run(argv, **kwargs):
        commands.append(list(map(str, argv)))
        r = subprocess.run(list(map(str, argv)), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, **kwargs)
        if str(argv[0]) != 'cpio':
            with gzip.open(out/'build.log.gz', 'ab') as f:
                f.write(r.stdout)
        r.check_returncode()
        return r.stdout
    with tempfile.TemporaryDirectory(prefix='px1-', dir=out) as tmp:
        work = Path(tmp)
        fs = work/'root'
        for name in ('bin', 'dev', 'proc', 'sys'):
            (fs/name).mkdir(parents=True)
        shutil.copy2('/bin/busybox', fs/'bin/busybox')
        if args.native:
            argv = ['g++', '-std=c++17', '-O2', '-g', '-static', '-pthread',
                    '-Wall', '-Wextra', '-Werror', probe/'probe.cpp', '-o', fs/'probe']
            if args.btf:
                argv += ['-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(ROOT/'kernel/tools/include'),
                         '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                         '-lelf', '-lz', '-lzstd']
            run(argv)
            if args.btf and (probe/'layouts.c').exists():
                run(['clang', '-target', 'bpf', '-O2', '-g', '-c', probe/'layouts.c',
                     '-o', fs/'layouts.o'])
            launch = '/probe'
        else:
            mod = work/'module'
            mod.mkdir()
            for source in ('probe.c', 'Makefile'):
                shutil.copy2(probe/source, mod/source)
            run(['make', '-s', '-C', ROOT/'kernel', 'O='+str(kernel),
                 'M='+str(mod), '-j2', 'modules'])
            shutil.copy2(mod/'probe.ko', fs/'probe.ko')
            launch = '/bin/busybox insmod /probe.ko && /bin/busybox rmmod probe'
            if (probe/'client.cpp').exists():
                run(['g++', '-std=c++17', '-O2', '-static', '-pthread', '-Wall', '-Wextra',
                     '-Werror', probe/'client.cpp', '-o', fs/'client'])
                launch = '/bin/busybox insmod /probe.ko && /client && /bin/busybox rmmod probe'
        (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
LAUNCH
status=$?
echo PX1_EXIT=$status
/bin/busybox poweroff -f
'''.replace('LAUNCH', launch))
        (fs/'init').chmod(0o755)
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        archive = run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'], cwd=fs, input=listing)
        initrd = work/'initrd.gz'
        initrd.write_bytes(gzip.compress(archive, compresslevel=1))
        argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
                            '-m', '512', '-kernel', kernel/'arch/x86/boot/bzImage',
                            '-initrd', initrd, '-append',
                            'console=ttyS0 loglevel=7 panic=-1 kunit.enable=0',
                            '-nographic', '-no-reboot']))
        commands.append(argv)
        log = work/'console.log'
        with log.open('wb') as f:
            process = subprocess.Popen(argv, stdout=f, stderr=subprocess.STDOUT)
            deadline = time.monotonic()+120
            try:
                while process.poll() is None and time.monotonic() < deadline:
                    time.sleep(.2)
                if process.poll() is None:
                    raise RuntimeError('KVM probe timed out')
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                raw = log.read_bytes()
                (out/'console.log.gz').write_bytes(gzip.compress(raw))
                (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        text = raw.decode(errors='replace')
        summary = '\n'.join(line for line in text.splitlines() if 'PX1_' in line)+'\n'
        (out/'summary.txt').write_text(summary)
        print(summary, end='')
        if ('PX1_EXIT=0' not in text or 'PX1_RESULT' not in text or
                any(marker in text for marker in ('WARNING:', 'Oops:', 'kernel BUG'))):
            raise RuntimeError('probe failed; see compressed console')


if __name__ == '__main__':
    main()
