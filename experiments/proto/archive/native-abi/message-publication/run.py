#!/usr/bin/env python3
"""Two small four-vCPU guests; direct acquire/release compilation is diagnostic."""
import argparse
import gzip
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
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
    compiler_controls = []
    summaries = []
    with tempfile.TemporaryDirectory(prefix='build-', dir=out) as scratch:
        work = Path(scratch)
        module = work / 'module'
        module.mkdir()

        def run(argv, check=True):
            commands.append(list(map(str, argv)))
            (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
            result = subprocess.run(commands[-1], capture_output=True, timeout=150)
            with gzip.open(out / 'build.log.gz', 'ab') as log:
                log.write(result.stdout + result.stderr)
            if check:
                result.check_returncode()
            return result

        for name in ('probe.c', 'abi.h', 'Makefile'):
            shutil.copy2(HERE / name, module / name)
        run(['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(args.kernel.resolve()),
             'M=' + str(module), '-j2', 'modules'])
        prefix = ['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                  '-I/usr/include/x86_64-linux-gnu']
        for name, macro in [('builtin', 'BUILTIN'), ('store', 'STORE_ONLY'), ('load', 'LOAD_ONLY')]:
            result = run([*prefix, '-D' + macro, '-c', HERE / 'component.c',
                          '-o', work / (name + '.o')], check=False)
            (out / (name + '-compiler.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
            compiler_controls.append({'name': name, 'returncode': result.returncode})
        run([*prefix, '-DBUILTIN', '-S', '-emit-llvm', HERE / 'component.c', '-o', work / 'builtin.ll'])
        (out / 'builtin-ir.ll.gz').write_bytes(gzip.compress((work / 'builtin.ll').read_bytes()))
        run([*prefix, '-c', HERE / 'component.c', '-o', work / 'component.o'])
        dump = run(['llvm-objdump-18', '-d', work / 'component.o']).stdout
        (out / 'bpf-disassembly.log.gz').write_bytes(gzip.compress(dump))
        native = run(['llvm-objdump-18', '-dr', module / 'probe.o']).stdout
        (out / 'native-disassembly.log.gz').write_bytes(gzip.compress(native))
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
             HERE / 'control.cpp',
             '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', work / 'control'])
        run(['clang-18', '--version'])
        run(['g++', '--version'])
        files = {'probe.ko': module / 'probe.ko', 'component.o': work / 'component.o',
                 'control': work / 'control'}
        for implementation in ('native', 'bpf'):
            target = out / implementation
            target.mkdir()
            text = guest.linux_guest(target, args.kernel.resolve() / 'arch/x86/boot/bzImage',
                                     files, '/bin/busybox dmesg -n 1\n'
                                     '/bin/busybox insmod /probe.ko && /control ' + implementation + '\n'
                                     'run_status=$?\n'
                                     '/bin/busybox dmesg > /kernel.log\n'
                                     # An emergency-level shutdown message interleaved
                                     # the archive even with dmesg -n 1 in run -02.
                                     'echo 0 > /proc/sys/kernel/printk\n'
                                     '/bin/busybox test "$run_status" -eq 0')
            with tarfile.open(fileobj=io.BytesIO(gzip.decompress(
                    (target / 'guest-logs.tar.gz').read_bytes()))) as logs:
                verifier = logs.extractfile('verifier.log').read().decode()
            if 'processed' not in verifier:
                raise RuntimeError('missing successful stock verifier log')
            done = re.search(r'PX3_MESSAGE_DONE implementation=\w+ trials=(\d+) failures=(\d+)', text)
            if not done or done.groups() != ('30000', '0'):
                raise RuntimeError('message publication did not pass its bounded checks')
            records = [dict(re.findall(r'(\w+)=([\w.-]+)', line))
                       for line in text.splitlines() if 'PX3_MESSAGE_' in line]
            summaries.append({'implementation': implementation, 'records': records})
        (out / 'summary.json').write_text(json.dumps({
            'runs': summaries, 'compiler_controls': compiler_controls,
            'scope': 'x86 observations; BPF uses stronger locked atomics, not direct acquire/release'
        }, indent=2) + '\n')


if __name__ == '__main__':
    main()
