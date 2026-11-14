#!/usr/bin/env python3
"""Check hardware-hint preservation before rebuilding the shared image."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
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
    payloads = dict(re.findall(r'^!(\d+) = !\{i64 (\d+)\}', text, re.M))
    hint_ids = re.findall(r'!ebpfos.koperation.payload !(\d+)', text)
    hints = len(hint_ids)
    if hints != count or any(int(payloads[index]) != 4354 for index in hint_ids):
        raise AssertionError(f'{count} source PAUSE instructions became {hints} hints: {result}')
    if any('~{memory}' not in line for line in text.splitlines()
           if 'asm sideeffect' in line):
        raise AssertionError('compiler memory clobber lost')
    return {'source_pause': count, 'lowered_pause': hints, 'passed': True}


def check_unit(tree, out, source):
    original = subprocess.check_output(['llvm-dis-18', str(source), '-o', '-'], text=True)
    expected = sum('asm sideeffect "pause"' in line for line in original.splitlines())
    result = out / 'original-definition.lowered.ll'
    environment = dict(os.environ, EBPFOS_TYPE_BTF=str(tree/'inputs/native.vmlinux'))
    subprocess.run(['opt-18', '-load-pass-plugin='+str(tree/'compiler/kop-bindings.so'),
                    '-load-pass-plugin='+str(tree/'compiler/assembly.so'),
                    '-passes=ebpfos-koperation-bindings,p-x86-lower,verify',
                    '-S', str(source), '-o', str(result)], check=True, env=environment,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    text = result.read_text()
    payloads = dict(re.findall(r'^!(\d+) = !\{i64 (\d+)\}', text, re.M))
    binding = re.search(r'!\{!"compiler_barrier", i32 (\d+)\}', text)
    if not binding:
        raise AssertionError('image compiler_barrier binding missing')
    expected_payload = (int(binding[1]) << 8) | 2
    actual = sum(int(payloads[index]) == expected_payload
                 for index in re.findall(r'!ebpfos.koperation.payload !(\d+)', text))
    if not expected or expected != actual:
        raise AssertionError(f'{source}: {expected} source hints became {actual}')
    return {'source': str(source), 'source_pause': expected,
            'lowered_pause': actual, 'passed': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--unit', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(lambda n: check(args.tree, args.out, n), (0, 1, 2)))
    if args.unit:
        rows.append(check_unit(args.tree, args.out, args.unit))
    (args.out/'summary.json').write_text(json.dumps(rows, indent=2)+'\n')
    print(json.dumps(rows))


if __name__ == '__main__':
    main()
