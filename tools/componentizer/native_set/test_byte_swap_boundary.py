#!/usr/bin/env python3
"""Byte-swap native boundary inference; host controls, not kernel execution."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    (work/'empty.def').write_text('')
    (work/'names').write_text('original\n')
    controls = []

    def compile_source(bits=64, expression=None):
        value = expression or f'__builtin_bswap{bits}(x)'
        (work/'source.c').write_text(
            'typedef unsigned long word; struct result {word first,second;};\n'
            'extern word outside(word);\n'
            '__attribute__((noinline)) struct result original(word x) {\n'
            f' word y={value}; return (struct result){{y,y^x}}; }}\n')
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c',
                        work/'source.c', '-o', work/'source.bc'], check=True,
                       capture_output=True)
        return subprocess.check_output(['llvm-dis-18', work/'source.bc', '-o', '-'], text=True)

    def check(name, ir, accepted):
        source = work/(name+'.ll')
        source.write_text(ir)
        subprocess.run(['opt-18', '-passes=verify', source, '-disable-output'],
                       check=True, capture_output=True)
        output = work/(name+'.bc')
        process = subprocess.run([args.tool.resolve(), source, work/'empty.def',
                                  '--scalar-interfaces='+str(work/'names'), output,
                                  work/(name+'.def')], check=True, capture_output=True)
        report = json.loads(process.stdout)
        assert report['exported'] == int(accepted), (name, report)
        if accepted:
            subprocess.run(['llvm-diff-18', source, output, 'original'],
                           check=True, capture_output=True)
        controls.append(dict(control=name, accepted=int(accepted),
                             reason=report['entries'][0].get('reason', '')))

    for bits in [16, 32, 64]:
        check('bswap'+str(bits), compile_source(bits), True)
    source = compile_source()
    pattern = r'(@llvm\.bswap\.i64\(i64 )(?:noundef )?%[0-9]+'
    for value in ['poison', 'undef']:
        altered, count = re.subn(pattern, r'\g<1>'+value, source, count=1)
        assert count == 1
        check('undefined_'+value, altered, False)
    check('ordinary_call', compile_source(expression='outside(x)'), False)
    check('other_intrinsic', compile_source(expression='__builtin_bitreverse64(x)'), False)
    check('unproved_overflow', compile_source(expression='__builtin_bswap64((long)x * 13)'), False)
    bundled, count = re.subn(r'(@llvm\.bswap\.i64\(i64 %[0-9]+\))',
                             r'\1 [ "deopt"(i64 0) ]', source, count=1)
    assert count == 1
    check('operand_bundle', bundled, False)
    (work/'controls.json').write_text(json.dumps(controls))
    print(json.dumps(dict(controls=len(controls), passed=True)))


if __name__ == '__main__':
    main()
