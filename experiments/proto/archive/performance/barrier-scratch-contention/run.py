#!/usr/bin/env python3
"""Bounded cache-sharing benchmark in two separate native/stock-JIT KVM guests."""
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
spec = importlib.util.spec_from_file_location('px3_guest', HERE / '../../native-abi/koperation-instructions/run.py')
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
    line_source = Path('/sys/devices/system/cpu/cpu0/cache/index0/coherency_line_size')
    try:
        line_text = line_source.read_text()
        host_line_bytes = int(line_text)
        (out / 'host-cache-line.log.gz').write_bytes(gzip.compress(line_text.encode()))
    except OSError:
        host_line_bytes = None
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
        run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
             '-I/usr/include/x86_64-linux-gnu', '-c', HERE / 'component.c', '-o', work / 'component.o'])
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
                            if line.startswith(('PX3_SCRATCH_MAP', 'PX3_SCRATCH_PROGRAM',
                                                'PX3_SCRATCH_LAYOUT', 'PX3_SCRATCH_DONE'))))
            with tarfile.open(fileobj=io.BytesIO(gzip.decompress(
                    (target / 'guest-logs.tar.gz').read_bytes()))) as logs:
                verifier = logs.extractfile('verifier.log').read().decode()
                jit = bytes.fromhex(logs.extractfile('jit.log').read().decode())
            if 'processed' not in verifier:
                raise RuntimeError('missing stock verifier evidence')
            (target / 'jit.bin.gz').write_bytes(gzip.compress(jit))
            (work / 'jit.bin').write_bytes(jit)
            run(['llvm-objcopy-18', '-I', 'binary', '-O', 'elf64-x86-64',
                 '--rename-section', '.data=.text,alloc,load,readonly,code', work / 'jit.bin', work / 'jit.elf'])
            dump = run(['llvm-objdump-18', '-d', work / 'jit.elf'])
            (target / 'jit-disassembly.log.gz').write_bytes(gzip.compress(dump))
            done = re.search(r'PX3_SCRATCH_DONE mode=\w+ samples=(\d+) calls=(\d+) failures=(\d+)', text)
            if not done or done.groups() != ('42', '10500000', '0'):
                raise RuntimeError('scratch benchmark did not pass its value/context checks')
            samples = [dict(re.findall(r'(\w+)=([\w.-]+)', line))
                       for line in text.splitlines() if 'PX3_SCRATCH_SAMPLE ' in line]
            groups = []
            for active in ('1', '4'):
                for variant in ('shared', 'packed', 'separated'):
                    selected = [s for s in samples if s['active'] == active and s['variant'] == variant]
                    values = [float(s['ns_per_worker_call']) for s in selected]
                    if len(values) != 7:
                        raise RuntimeError('missing timed sample')
                    groups.append({'active': int(active), 'variant': variant, 'median_ns': statistics.median(values),
                                   'minimum_ns': min(values), 'maximum_ns': max(values),
                                   'no_interval_overlap': sum(int(s['overlap_ns']) == 0 for s in selected)})
            layout = re.search(r'PX3_SCRATCH_LAYOUT mode=\w+ base_mod64=(\d+) bytes=(\d+) values_changed=(\d+)', text)
            summaries.append({'implementation': implementation, 'layout': list(map(int, layout.groups())),
                              'groups': groups, 'samples': samples})
        (out / 'summary.json').write_text(json.dumps({'runs': summaries, 'host_cache_line_bytes': host_line_bytes,
            'scope': 'pinned-worker scratch placement cost in x86 KVM; no memory-ordering proof'}, indent=2) + '\n')
        print(json.dumps([{'implementation': s['implementation'], 'layout': s['layout'], 'groups': s['groups']}
                          for s in summaries], indent=2))


if __name__ == '__main__':
    main()
