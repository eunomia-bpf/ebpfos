#!/usr/bin/env python3
"""Stock private-stack recursion behavior under real self-NMI entry."""
import argparse
import contextlib
import csv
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


def extract(out, error):
    fields = ['run','implementation','record','instance','mode','insns','jit_bytes','processed',
              'cpu','task_attempts','reported_task_calls','reported_task_errors','nmi_attempts',
              'reported_nmi_calls','reported_nmi_errors','recursion_misses','fires','outer_live',
              'timeouts','missing_regs','not_nmi','irq_enabled','changed_state','stack_depth',
              'private_outer','private_inner','elapsed_ns','failures','status','error']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for implementation in ('native', 'bpf'):
            target = out / implementation
            console = target / 'linux-console.log.gz'
            if not console.exists():
                continue
            text = gzip.decompress(console.read_bytes()).decode(errors='replace')
            for line in text.splitlines():
                if line.startswith('PX3_NMI_'):
                    values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
                    values.pop('implementation', None)
                    writer.writerow(dict(run=out.name, implementation=implementation,
                                         record=line.split()[0][len('PX3_NMI_'):].lower(), **values))
                elif line.startswith('PX3_EXIT='):
                    writer.writerow(dict(run=out.name, implementation=implementation, record='exit', status=line.split('=')[1]))
            archive = target / 'guest-logs.tar.gz'
            if implementation == 'bpf' and archive.exists():
                with tarfile.open(fileobj=io.BytesIO(gzip.decompress(archive.read_bytes()))) as logs:
                    for instance in range(2):
                        try:
                            log = logs.extractfile(f'verifier{instance}.log').read().decode()
                        except KeyError:
                            continue
                        counts = re.findall(r'processed (\d+) insns', log)
                        if counts:
                            writer.writerow(dict(run=out.name, implementation=implementation, record='verifier',
                                                 instance=instance, processed=counts[-1]))
        if error:
            writer.writerow(dict(run=out.name, record='error', error=error))
        build = out / 'build.log.gz'
        if build.exists():
            text = gzip.decompress(build.read_bytes()).decode(errors='replace')
            for symbol in re.findall(r'modpost: "([^"]+)" .*undefined!', text):
                writer.writerow(dict(run=out.name, record='undefined_symbol', error=symbol))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands, reports, error = [], [], ''
    try:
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
            run(['qemu-system-x86_64', '--version'])
            files = {'probe.ko': module / 'probe.ko', 'component.o': work / 'component.o', 'control': work / 'control'}
            for name, source in files.items():
                (out / (name + '.gz')).write_bytes(gzip.compress(source.read_bytes()))
            for implementation in ('native', 'bpf'):
                target = out / implementation
                target.mkdir()
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        text = guest.linux_guest(target, args.kernel.resolve() / 'arch/x86/boot/bzImage', files,
                                                 '/bin/busybox dmesg -n 1\n'
                                                 '/bin/busybox insmod /probe.ko && /control ' + implementation + '\n'
                                                 'run_status=$?\n/bin/busybox dmesg > /kernel.log\n'
                                                 'echo 0 > /proc/sys/kernel/printk\n'
                                                 '/bin/busybox test "$run_status" -eq 0')
                finally:
                    report = target / 'linux-summary.txt'
                    if report.exists():
                        report.with_suffix('.txt.gz').write_bytes(gzip.compress(report.read_bytes()))
                        report.unlink()
                print('\n'.join(line for line in text.splitlines() if line.startswith(('PX3_NMI_', 'PX3_EXIT='))))
                if implementation == 'bpf':
                    with tarfile.open(fileobj=io.BytesIO(gzip.decompress((target / 'guest-logs.tar.gz').read_bytes()))) as logs:
                        for instance in range(2):
                            jit = bytes.fromhex(logs.extractfile(f'jit{instance}.log').read().decode())
                            (target / f'jit{instance}.bin.gz').write_bytes(gzip.compress(jit))
                            (work / 'jit.bin').write_bytes(jit)
                            run(['llvm-objcopy-18', '-I', 'binary', '-O', 'elf64-x86-64',
                                 '--rename-section', '.data=.text,alloc,load,readonly,code', work / 'jit.bin', work / 'jit.elf'])
                            dump = run(['llvm-objdump-18', '-d', work / 'jit.elf'])
                            (target / f'jit{instance}-disassembly.log.gz').write_bytes(gzip.compress(dump))
                if f'PX3_NMI_DONE implementation={implementation} failures=0' not in text:
                    raise RuntimeError('NMI private-stack controls failed')
                reports.append({'implementation': implementation,
                                'results': [dict(re.findall(r'(\w+)=([\w.-]+)', line)) for line in text.splitlines()
                                            if line.startswith('PX3_NMI_RESULT ')]})
            (out / 'summary.json').write_text(json.dumps(reports, indent=2) + '\n')
    except Exception as exc:
        error = str(exc)
        raise
    finally:
        extract(out, error)


if __name__ == '__main__':
    main()
