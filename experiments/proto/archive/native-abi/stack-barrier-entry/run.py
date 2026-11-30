#!/usr/bin/env python3
"""Stack barrier code and actual hard-timer nesting in separate native/stock-JIT KVM guests."""
import argparse
import contextlib
import gzip
import importlib.util
import io
import json
import re
import shutil
import statistics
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
    commands = []
    summaries = []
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
        for variant in range(4):
            obj = work / f'v{variant}.o'
            common = ['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                      '-I/usr/include/x86_64-linux-gnu', f'-DVARIANT={variant}']
            run(common + ['-c', HERE / 'component.c', '-o', obj])
            ir = run(common + ['-S', '-emit-llvm', HERE / 'component.c', '-o', '-'])
            (out / f'v{variant}-ir.ll.gz').write_bytes(gzip.compress(ir))
            dump = run(['llvm-objdump-18', '-dr', obj])
            (out / f'v{variant}-bpf-disassembly.log.gz').write_bytes(gzip.compress(dump))
        for atomic in range(2):
            obj = work / f'range{atomic}.o'
            run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                 '-I/usr/include/x86_64-linux-gnu', f'-DWITH_ATOMIC={atomic}',
                 '-c', HERE / 'range.c', '-o', obj])
            dump = run(['llvm-objdump-18', '-dr', obj])
            (out / f'range{atomic}-disassembly.log.gz').write_bytes(gzip.compress(dump))
        dump = run(['llvm-objdump-18', '-dr', module / 'probe.o'])
        (out / 'native-disassembly.log.gz').write_bytes(gzip.compress(dump))
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
             HERE / 'control.cpp', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', work / 'control'])
        run(['clang-18', '--version'])
        run(['g++', '--version'])
        files = {'probe.ko': module / 'probe.ko', 'control': work / 'control'}
        files.update({f'v{i}.o': work / f'v{i}.o' for i in range(4)})
        files.update({f'range{i}.o': work / f'range{i}.o' for i in range(2)})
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
                            if line.startswith(('PX3_STACK_LOAD', 'PX3_STACK_PROGRAM',
                                                'PX3_STACK_NESTED', 'PX3_STACK_RANGE', 'PX3_STACK_DONE'))))
            with tarfile.open(fileobj=io.BytesIO(gzip.decompress(
                    (target / 'guest-logs.tar.gz').read_bytes()))) as logs:
                negative = logs.extractfile('range1.log').read().decode()
                if 'math between map_value pointer and register with unbounded min value' not in negative:
                    raise RuntimeError('range control failed for an unrelated reason')
                (target / 'range-negative.log.gz').write_bytes(gzip.compress(negative.encode()))
                for variant in range(4):
                    verifier = logs.extractfile(f'verifier{variant}.log').read().decode()
                    if 'processed' not in verifier:
                        raise RuntimeError('missing stock verifier evidence')
                    jit = bytes.fromhex(logs.extractfile(f'jit{variant}.log').read().decode())
                    (target / f'jit{variant}.bin.gz').write_bytes(gzip.compress(jit))
                    (work / 'jit.bin').write_bytes(jit)
                    run(['llvm-objcopy-18', '-I', 'binary', '-O', 'elf64-x86-64',
                         '--rename-section', '.data=.text,alloc,load,readonly,code', work / 'jit.bin', work / 'jit.elf'])
                    dump = run(['llvm-objdump-18', '-d', work / 'jit.elf'])
                    (target / f'jit{variant}-disassembly.log.gz').write_bytes(gzip.compress(dump))
            if f'PX3_STACK_DONE mode={implementation} failures=0' not in text or 'PX3_EXIT=0' not in text:
                raise RuntimeError('stack value/context controls failed')
            samples = [dict(re.findall(r'(\w+)=([\w.-]+)', line))
                       for line in text.splitlines() if 'PX3_STACK_SAMPLE ' in line]
            groups = []
            for variant in ('0', '1'):
                values = [float(s['ns_per_call']) for s in samples if s['variant'] == variant]
                if len(values) != 7:
                    raise RuntimeError('missing timed sample')
                groups.append({'variant': int(variant), 'median_ns': statistics.median(values),
                               'minimum_ns': min(values), 'maximum_ns': max(values)})
            nested = [dict(re.findall(r'(\w+)=([\w.-]+)', line))
                      for line in text.splitlines() if 'PX3_STACK_NESTED ' in line]
            offsets = [dict(re.findall(r'(\w+)=([\w.-]+)', line))
                       for line in text.splitlines() if 'PX3_STACK_IP ' in line]
            summaries.append({'implementation': implementation, 'groups': groups, 'samples': samples,
                              'nested': nested, 'interrupted_offsets': offsets})
        (out / 'summary.json').write_text(json.dumps({'runs': summaries,
            'scope': 'x86 stack barrier code and real hard-timer nesting; no memory-model proof'}, indent=2) + '\n')
        print(json.dumps([{'implementation': s['implementation'], 'groups': s['groups']}
                          for s in summaries], indent=2))


if __name__ == '__main__':
    main()
