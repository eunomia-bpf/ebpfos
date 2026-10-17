#!/usr/bin/env python3
"""Real NMIs across partial SYSCALL state: GS-only versus IST plus CR3 selection."""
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
    fields = ['run','record','mode','stage','round','rip','cs','ss','rflags','gs_base','cr3','rsp',
              'changed_bytes','dirty_words','calls','wrong_slot','user_stack','kernel_stack','ist_stack',
              'context_errors','original_cr3','original_gs','saved_rsp','saved_cs','active_cr3','value',
              'scratch','round_trips','delivered','user_returns','user_scratch','ist_scratch',
              'user_errors','failures','injections','returns','error']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if line.startswith('PX3_NEST_'):
                values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
                writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_NEST_'):].lower(), **values))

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
                    extract(out, f'PX3_NEST_BUILD_FAILURE error={result.returncode}')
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
        done = re.search(r'PX3_NEST_DONE ([^\n]+)', text)
        if not done:
            raise RuntimeError('NMI guest did not complete; see instruction.log.gz')
        summary = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', done[1])}
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        if summary.get('delivered') != 256 or summary.get('wrong_slot') != 64 or summary.get('user_scratch') != 96 or summary.get('ist_scratch') != 128 or summary.get('user_returns') != 64 or summary.get('failures') != 0:
            raise RuntimeError('NMI state, delivery or restoration differed')
        if 'PX3_NEST_HOST injections=256 returns=256' not in text:
            raise RuntimeError('host did not complete 256 injection requests')
        print('PX3_NEST ' + ' '.join(f'{key}={value}' for key, value in summary.items()))

if __name__ == '__main__':
    main()
