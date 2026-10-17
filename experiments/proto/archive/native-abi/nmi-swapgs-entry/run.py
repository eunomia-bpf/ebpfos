#!/usr/bin/env python3
"""Real KVM NMIs at native SWAPGS boundaries, no Linux image or BPF loader."""
import argparse
import csv
import gzip
import json
import re
import subprocess
import tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent

def extract(out, text):
    fields = ['run', 'record', 'mode', 'stage', 'round', 'rip', 'cs', 'rflags', 'gs_base',
              'calls', 'active_kernel', 'active_other', 'swaps', 'wrong_owner', 'restore_errors',
              'saved_cpl_errors', 'irq_enabled', 'sequence_errors', 'before', 'selected', 'after',
              'delivered', 'expected_wrong_owner', 'failures', 'final_gs', 'injections', 'error']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if line.startswith('PX3_NMI_'):
                values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
                writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_NMI_'):].lower(), **values))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = []
    with tempfile.TemporaryDirectory(prefix='build-', dir=out) as scratch:
        work = Path(scratch)
        def run(argv, execution=False):
            commands.append(list(map(str, argv)))
            (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
            result = subprocess.run(commands[-1], capture_output=True, timeout=60)
            if execution:
                (out / 'instruction.log.gz').write_bytes(gzip.compress(result.stdout + result.stderr))
                extract(out, result.stdout.decode(errors='replace'))
            else:
                with gzip.open(out / 'build.log.gz', 'ab') as log:
                    log.write(result.stdout + result.stderr)
                if result.returncode:
                    extract(out, f'PX3_NMI_BUILD_FAILURE error={result.returncode}')
            result.check_returncode()
            return result.stdout.decode(errors='replace')
        run(['clang++-18', '--version'])
        run(['uname', '-a'])
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-ffreestanding',
             '-fno-exceptions', '-fno-rtti', '-fno-stack-protector', '-fno-pic', '-no-pie',
             '-mno-red-zone', '-mno-sse', '-mno-mmx', '-nostdlib',
             '-Wl,-T,' + str(HERE / 'guest.ld'), '-Wl,--build-id=none',
             HERE / 'guest.cpp', '-o', work / 'guest.elf'])
        run(['llvm-objcopy-18', '-O', 'binary', work / 'guest.elf', work / 'guest.bin'])
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', HERE / 'kvm.cpp', '-o', work / 'kvm'])
        run(['llvm-objdump-18', '-d', work / 'guest.elf'])
        for name in ('guest.elf', 'guest.bin', 'kvm'):
            (out / (name + '.gz')).write_bytes(gzip.compress((work / name).read_bytes()))
        text = run([work / 'kvm', work / 'guest.bin'], execution=True)
        done = re.search(r'PX3_NMI_DONE ([^\n]+)', text)
        if not done:
            raise RuntimeError('NMI guest did not complete; see instruction.log.gz')
        summary = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', done[1])}
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        if summary.get('delivered') != 256 or summary.get('expected_wrong_owner') != 64 or summary.get('failures') != 0:
            raise RuntimeError('NMI state, delivery or restoration differed')
        if 'PX3_NMI_HOST injections=256' not in text:
            raise RuntimeError('host did not complete 256 injection requests')
        print('PX3_NMI ' + ' '.join(f'{key}={value}' for key, value in summary.items()))

if __name__ == '__main__':
    main()
