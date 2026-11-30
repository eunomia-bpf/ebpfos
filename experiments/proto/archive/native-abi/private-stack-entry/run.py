#!/usr/bin/env python3
"""Measure private-stack entry contracts in two small KVM guests."""
import argparse
import contextlib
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
spec = importlib.util.spec_from_file_location('px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands, reports = [], []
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

        for name in ('probe.c', 'abi.h', 'px3_trace.h', 'Makefile'):
            shutil.copy2(HERE / name, module / name)
        run(['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(args.kernel.resolve()),
             'M=' + str(module), '-j2', 'modules'])
        common = ['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3', '-I/usr/include/x86_64-linux-gnu']
        run(common + ['-c', HERE / 'component.c', '-o', work / 'component.o'])
        ir = run(common + ['-S', '-emit-llvm', HERE / 'component.c', '-o', '-'])
        (out / 'component.ll.gz').write_bytes(gzip.compress(ir))
        for name, obj in [('bpf', work / 'component.o'), ('native', module / 'probe.o')]:
            dump = run(['llvm-objdump-18', '-dr', obj])
            (out / (name + '-disassembly.log.gz')).write_bytes(gzip.compress(dump))
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
             HERE / 'control.cpp', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', work / 'control'])
        run(['clang-18', '--version'])
        run(['g++', '--version'])
        files = {'probe.ko': module / 'probe.ko', 'component.o': work / 'component.o', 'control': work / 'control'}
        for implementation in ('native', 'bpf'):
            target = out / implementation
            target.mkdir()
            with contextlib.redirect_stdout(io.StringIO()):
                text = guest.linux_guest(target, args.kernel.resolve() / 'arch/x86/boot/bzImage', files,
                                         '/bin/busybox dmesg -n 1\n'
                                         '/bin/busybox insmod /probe.ko && /control ' + implementation + '\n'
                                         'run_status=$?\n/bin/busybox dmesg > /kernel.log\n'
                                         'echo 0 > /proc/sys/kernel/printk\n'
                                         '/bin/busybox test "$run_status" -eq 0')
            report = target / 'linux-summary.txt'
            report.with_suffix('.txt.gz').write_bytes(gzip.compress(report.read_bytes()))
            report.unlink()
            print('\n'.join(line for line in text.splitlines()
                            if line.startswith(('PX3_PRIVATE_PROGRAM', 'PX3_PRIVATE_RESULT', 'PX3_PRIVATE_DONE'))))
            with tarfile.open(fileobj=io.BytesIO(gzip.decompress((target / 'guest-logs.tar.gz').read_bytes()))) as logs:
                if implementation == 'bpf':
                    for instance in range(2):
                        verifier = logs.extractfile(f'verifier{instance}.log').read().decode()
                        if 'processed' not in verifier:
                            raise RuntimeError('missing stock verifier evidence')
                        jit = bytes.fromhex(logs.extractfile(f'jit{instance}.log').read().decode())
                        (target / f'jit{instance}.bin.gz').write_bytes(gzip.compress(jit))
                        (work / 'jit.bin').write_bytes(jit)
                        run(['llvm-objcopy-18', '-I', 'binary', '-O', 'elf64-x86-64',
                             '--rename-section', '.data=.text,alloc,load,readonly,code', work / 'jit.bin', work / 'jit.elf'])
                        dump = run(['llvm-objdump-18', '-d', work / 'jit.elf'])
                        (target / f'jit{instance}-disassembly.log.gz').write_bytes(gzip.compress(dump))
            if f'PX3_PRIVATE_DONE implementation={implementation} failures=0' not in text:
                raise RuntimeError('private-stack entry controls failed')
            reports.append({'implementation': implementation,
                            'results': [dict(re.findall(r'(\w+)=([\w.-]+)', line)) for line in text.splitlines()
                                        if 'PX3_PRIVATE_RESULT ' in line],
                            'offsets': [dict(re.findall(r'(\w+)=([\w.-]+)', line)) for line in text.splitlines()
                                        if 'PX3_PRIVATE_IP ' in line]})
        (out / 'summary.json').write_text(json.dumps(reports, indent=2) + '\n')


if __name__ == '__main__':
    main()
