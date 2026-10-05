#!/usr/bin/env python3
"""Clang read-only aggregate data across source units; host diagnostics only."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
struct options { long bias; long scales[2]; const long *selected; };
const long choices[3] = {3, 5, 11};
const struct options settings = {7, {3, 5}, &choices[1]};
long first(long x) { return x + ((const volatile struct options *)&settings)->bias; }
long second(long x) { return x * *((const volatile struct options *)&settings)->selected; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker, splitter = args.linker.resolve(), args.splitter.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-unit-constants-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        (work / 'members.txt').write_text('first\nsecond\n')
        table = work / 'units.tsv'
        table.write_text('function\tunit\nfirst\tsource.bc\nsecond\tsource.bc\n')
        command = [linker, '--members', work / 'members.txt', '--units', table,
                   '--out', work / 'linked.bc', '--graph', args.out / 'calls.tsv']
        run(*command)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'linked.ll')
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'linked.so')
        lib = ctypes.CDLL(str(work / 'linked.so'))
        for name in ('first', 'second'):
            entry = getattr(lib, name)
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            for value in (-101, -1, 0, 1, 101):
                assert entry(value) == (value + 7 if name == 'first' else value * 5)
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('first\t1000\nsecond\t2000\n')
        native.write_text('first\nsecond\n')
        run(splitter, '--input', work / 'source.bc', '--out', work / 'cut', '--count', '2',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
        assert {row['function'] for row in rows} == {'first', 'second'}
        table.write_text('function\tunit\n' + ''.join(row['function'] + '\t' + row['unit'] + '\n' for row in rows))
        run(*command)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'cut-linked.ll')
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'cut.so')
        lib = ctypes.CDLL(str(work / 'cut.so'))
        for name in ('first', 'second'):
            entry = getattr(lib, name)
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            for value in (-101, -1, 0, 1, 101):
                assert entry(value) == (value + 7 if name == 'first' else value * 5)
        run('clang', '-c', work / 'linked.bc', '-o', work / 'linked.o')
        symbols = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / 'linked.o').stdout)[0]['Symbols']
        for name in ('settings', 'choices'):
            assert sum(row['Symbol']['Name']['Name'] == name and row['Symbol']['Type']['Name'] == 'Object'
                       for row in symbols) == 1
        # Matching initializer bytes cannot excuse changed type layout; equal
        # types cannot excuse changed contents or independent writable state.
        for name, source, reason in [
            ('value', SOURCE.replace('{7, {3, 5},', '{8, {3, 5},'), 'duplicate state needs binding: settings'),
            ('offset', SOURCE.replace('&choices[1]', '&choices[2]'), 'duplicate state needs binding: settings'),
            ('symbol', SOURCE.replace('choices', 'alternate_choices'), 'duplicate state needs binding: settings'),
            ('layout', SOURCE.replace('long bias;', 'int bias; int padding;')
                .replace('{7, {3, 5}, &choices[1]}', '{7, 0, {3, 5}, &choices[1]}'),
                'data type mismatch: settings'),
            ('mutable', SOURCE.replace('const struct options settings', 'struct options settings'), 'duplicate state needs binding: settings'),
        ]:
            (work / 'bad.c').write_text(source)
            run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', work / 'bad.c', '-o', work / 'bad.bc')
            table.write_text('function\tunit\nfirst\t' + ('bad.bc' if name == 'mutable' else 'source.bc') + '\nsecond\tbad.bc\n')
            result = run(*command, ok=False)
            assert result.returncode and reason in result.stderr, result.stderr
            (args.out / (name + '-refusal.log')).write_text(result.stderr)
    print('LK_UNIT_CONSTANTS_HOST_PASS equivalent Clang/U-cut aggregate constants coalesced; 20 native results; layout/value/GEP/symbol/writable conflicts refused; KVM unmeasured')


if __name__ == '__main__':
    main()
