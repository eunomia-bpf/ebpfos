#!/usr/bin/env python3
"""Host diagnostic for local callback identity across native/LTO link orders."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='native-identity-') as name:
        work = Path(name)
        source_root, native_root = work / 'source', work / 'native'
        (source_root / 'src').mkdir(parents=True)
        (source_root / 'src/shared.h').write_text('static __attribute__((noinline)) long target(long x) { return x+UNIT_VALUE; }\n')
        for unit, value in (('first', 7), ('second', 19), ('absent', 31)):
            source = source_root / 'src' / (unit + '.c')
            source.write_text(f'#define UNIT_VALUE {value}\n#include "shared.h"\n'
                              f'void *{unit}_address(void) {{ return target; }}\n')
            run('clang', '-O1', '-g', '-emit-llvm', '-c', Path('src') / source.name,
                '-o', work / (unit + '.bc'), cwd=source_root)
        shutil.copytree(source_root, native_root)
        main = work / 'main.c'
        main.write_text('#include <stdio.h>\nextern void *first_address(void), *second_address(void);\n'
                        'int main(void) { printf("%lx %lx\\n", (unsigned long)first_address(), '
                        '(unsigned long)second_address()); }\n')
        live = work / 'live'
        run('clang', '-g', '-O1', '-fno-pie', '-no-pie', 'src/first.c', 'src/second.c', main,
            '-o', live, cwd=native_root)
        first, second = [int(address, 16) for address in run(live).stdout.split()]
        ir = work / 'source.bc'
        run('llvm-link', work / 'second.bc', work / 'first.bc', work / 'absent.bc', '-o', ir)
        names = [line.split()[-1] for line in run('llvm-nm', '--defined-only', ir).stdout.splitlines()
                 if line.split()[-1].startswith('target')]
        assert len(names) == 3
        # A same-looking LTO symbol can already carry the wrong native address.
        addresses = work / 'input.tsv'
        addresses.write_text(''.join(f'{symbol} {first:x}\n' for symbol in names))
        result = work / 'output.tsv'
        run(args.tool.resolve(), live, ir, addresses, result)
        resolved = {symbol: int(address, 16) for symbol, address in
                    (line.split() for line in result.read_text().splitlines())}
        # LLVM preserves the first linked local name and numbers later ones.
        assert resolved['target'] == second
        assert sorted(resolved.values()) == sorted((first, second))
        assert len(resolved) == 2, 'a missing native callback must stay unavailable'
        ambiguous = work / 'ambiguous'
        run('clang', '-g', '-O1', '-fno-pie', '-no-pie', 'src/first.c', 'src/first.c',
            'src/second.c', main, '-Wl,--allow-multiple-definition', '-o', ambiguous, cwd=native_root)
        run(args.tool.resolve(), ambiguous, ir, addresses, result)
        resolved = dict(line.split() for line in result.read_text().splitlines())
        assert list(resolved) == ['target'], 'ambiguous source origins must stay unavailable'
        print('PASS header-defined duplicate locals, snapshot roots, source-unit identity, reversed LTO order, wrong existing suffix, missing/ambiguous targets')


if __name__ == '__main__':
    main()
