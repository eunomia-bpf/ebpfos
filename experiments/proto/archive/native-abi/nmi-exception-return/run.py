#!/usr/bin/env python3
"""Measure queued NMI entry after #UD return while the outer NMI still owns its stack."""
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
    fields = ['run','record','mode','trial','ordinal','sequence','rip','cs','rflags','rsp',
              'masked_before','pending_before','injected_before','masked_after','pending_after','injected_after',
              'scratch','saved_rsp','saved_rip','saved_cs','flags','intact','delivered','faults','max_depth',
              'outer_depth','changed_words','frame_changed','hardware_changed','fault_rsp','fault_rip',
              'failures','injections','queued','tails','fault_tails','resumes','error']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if line.startswith('PX3_EXC_'):
                values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
                writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_EXC_'):].lower(), **values))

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
                    extract(out, f'PX3_EXC_BUILD_FAILURE error={result.returncode}')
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
        done = [dict((key, int(value)) for key, value in re.findall(r'(\w+)=(\d+)', line))
                for line in text.splitlines() if line.startswith('PX3_EXC_DONE ')]
        (out / 'summary.json').write_text(json.dumps(done, indent=2) + '\n')
        if len(done) != 64 or any(r['delivered'] != 2 or r['faults'] != 1 or r['max_depth'] != 2 or r['outer_depth'] != 1 or r['failures'] for r in done):
            raise RuntimeError('Exception/NMI nesting, delivery or outer context differed')
        for mode in range(2):
            group = [r for r in done if r['mode'] == mode]
            print('PX3_EXC mode=%d trials=%d delivered=%d changed_words=%d frame_changed=%d hardware_changed=%d failures=%d' %
                  (mode, len(group), sum(r['delivered'] for r in group), sum(r['changed_words'] for r in group),
                   sum(r['frame_changed'] for r in group), sum(r['hardware_changed'] for r in group), sum(r['failures'] for r in group)))

if __name__ == '__main__':
    main()
