#!/usr/bin/env python3
"""Native result shift domains; host diagnostics, not execution evidence."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    cases = [
        ('left', 'x << shift', 63),
        ('right', 'x >> shift', 63),
        ('signed_right', '(unsigned long)((long)x >> shift)', 63),
        ('mixed_width', 'mode ? (unsigned)((int)x >> shift) : x >> shift', 31),
        ('extended', 'x >> (unsigned long)shift', 63),
        ('arithmetic', 'x >> (shift + 1)', None),
        ('truncated', 'x >> (unsigned char)shift', None),
        ('overflowing', '(unsigned long)((long)(x >> shift) * 13)', None),
        ('divide', '(x >> shift) / mode', None),
        ('call', 'outside(x >> shift)', None),
    ]
    for label, expression, maximum in cases:
        folder = args.out/label
        folder.mkdir(exist_ok=True)
        # Use int for truncation control; ordinary shift formals remain u8.
        formal = 'unsigned' if label == 'truncated' else 'unsigned char'
        (folder/'source.c').write_text(
            'struct result {unsigned long a,b;}; extern unsigned long outside(unsigned long);\n'
            f'__attribute__((noinline)) struct result original(unsigned long x, {formal} shift, unsigned mode) {{\n'
            f' unsigned long y={expression}; return (struct result){{y,y^x}}; }}\n')
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c',
                        folder/'source.c', '-o', folder/'source.bc'], check=True, capture_output=True)
        (folder/'empty.def').write_text('')
        (folder/'names').write_text('original\n')
        process = subprocess.run([args.tool.resolve(), folder/'source.bc', folder/'empty.def',
                                  '--scalar-interfaces='+str(folder/'names'), folder/'after.bc',
                                  folder/'after.def'], check=True, capture_output=True)
        report = json.loads(process.stdout)
        accepted = maximum is not None
        assert report['exported'] == int(accepted), (label, report)
        if accepted:
            bounds = report['entries'][0]['scalar_shift_bounds']
            assert bounds == [dict(argument=1, maximum=maximum)], (label, bounds)
            assert f'NATIVE_ARG(__ebpfos_native_result_original, 1, "arg:max:{maximum}")' in (folder/'after.def').read_text()
            text = subprocess.check_output(['llvm-dis-18', folder/'after.bc', '-o', '-'], text=True)
            assert f'!"arg:max:{maximum}"' in text
            subprocess.run(['llvm-diff-18', folder/'source.bc', folder/'after.bc', 'original'], check=True, capture_output=True)
        rows.append(dict(control=label, exported=int(accepted), maximum=maximum,
                         reason=report['entries'][0].get('reason', '')))
    (args.out/'controls.json').write_text(json.dumps(rows))
    print(json.dumps(dict(passed=True, controls=len(rows))))


if __name__ == '__main__':
    main()
