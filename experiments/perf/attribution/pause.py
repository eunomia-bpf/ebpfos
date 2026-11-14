#!/usr/bin/env python3
"""Check hardware-hint preservation before rebuilding the shared image."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess


def check(tree, out, count):
    source = out / f'pause-{count}.ll'
    result = source.with_suffix('.lowered.ll')
    assembly = r'\0A'.join(['pause'] * count)
    source.write_text(f'''target triple = "x86_64-pc-linux-gnu"
define void @hint() {{
  call void asm sideeffect "{assembly}", "~{{memory}},~{{dirflag}},~{{fpsr}},~{{flags}}"()
  ret void
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"compiler_barrier", i32 17}}
''')
    subprocess.run(['opt-18', '-load-pass-plugin='+str(tree/'compiler/assembly.so'),
                    '-passes=p-x86-lower,verify', '-S', str(source), '-o', str(result)],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    text = result.read_text()
    # Payload (17 << 8) | 2 is the existing hardware PAUSE hint ABI.
    hints = len(re.findall(r'^\s*%.*?call.*?asm sideeffect.*?!ebpfos.koperation.payload', text, re.M))
    if hints != count or (count and 'i64 4354' not in text):
        raise AssertionError(f'{count} source PAUSE instructions became {hints} hints: {result}')
    if any('~{memory}' not in line for line in text.splitlines()
           if 'asm sideeffect' in line):
        raise AssertionError('compiler memory clobber lost')
    return {'source_pause': count, 'lowered_pause': hints, 'passed': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(lambda n: check(args.tree, args.out, n), (0, 1, 2)))
    (args.out/'summary.json').write_text(json.dumps(rows, indent=2)+'\n')
    print(json.dumps(rows))


if __name__ == '__main__':
    main()
