#!/usr/bin/env python3
"""Queue real NMIs during an active IST handler and observe blocking through IRETQ."""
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
    fields = ['run','record','trial','ordinal','sequence','rip','cs','rflags','rsp',
              'masked_before','pending_before','injected_before','masked_after','pending_after','injected_after',
              'scratch','saved_rsp','saved_rip','saved_cs','flags','seen_after_queue','intact',
              'trials','delivered','max_depth','same_scratch','same_rsp','same_rip','second_in_handler',
              'failures','injections','queued','tails','returns','error']
    with (out / 'measurements.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for line in text.splitlines():
            if line.startswith('PX3_QUEUE_'):
                values = dict(re.findall(r'(\w+)=([\w.-]+)', line))
                writer.writerow(dict(run=out.name, record=line.split()[0][len('PX3_QUEUE_'):].lower(), **values))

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
                    extract(out, f'PX3_QUEUE_BUILD_FAILURE error={result.returncode}')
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
        done = re.search(r'PX3_QUEUE_DONE ([^\n]+)', text)
        if not done:
            raise RuntimeError('NMI guest did not complete; see instruction.log.gz')
        summary = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', done[1])}
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        if summary.get('delivered') != 128 or summary.get('max_depth') != 1 or summary.get('intact') != 128 or summary.get('failures') != 0:
            raise RuntimeError('NMI delivery, nesting or live stack words differed')
        if 'PX3_QUEUE_HOST injections=64 queued=64 tails=128 returns=64' not in text:
            raise RuntimeError('host did not complete the 64 paired NMI requests')
        print('PX3_QUEUE ' + ' '.join(f'{key}={value}' for key, value in summary.items()))

if __name__ == '__main__':
    main()
