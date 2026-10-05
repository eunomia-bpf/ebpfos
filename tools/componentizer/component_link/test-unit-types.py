#!/usr/bin/env python3
"""Real Clang aggregate units: type merging and ABI refusal, host diagnostics."""
import argparse
import csv
import ctypes
from pathlib import Path
import shutil
import subprocess
import tempfile


DECLARATION = 'struct payload { long a; char b; long c; };'
SOURCE = DECLARATION + '''
__attribute__((noinline)) long shared(struct payload value) {
    return value.a + 2 * value.b + 3 * value.c;
}
__attribute__((noinline)) long first(long x) {
    struct payload value = {x, x + 1, x + 2};
    return shared(value);
}
__attribute__((noinline)) long second(long x) {
    struct payload value = {x + 3, x + 4, x + 5};
    return shared(value);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker = args.linker.resolve()
    splitter = args.splitter.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-unit-types-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        (work / 'members.txt').write_text('first\nsecond\nshared\n')
        table = work / 'units.tsv'

        def units(shared='source.bc'):
            table.write_text('function\tunit\nfirst\tsource.bc\nsecond\tsource.bc\nshared\t' + shared + '\n')

        units()
        command = [linker, '--members', work / 'members.txt', '--units', table,
                   '--out', work / 'linked.bc', '--graph', work / 'calls.tsv']
        run(*command)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'linked.ll')
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'linked.so')
        library = ctypes.CDLL(str(work / 'linked.so'))
        for name, offset in [('first', 8), ('second', 26)]:
            entry = getattr(library, name)
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            for value in [-101, -1, 0, 1, 101]:
                assert entry(value) == 6 * value + offset
        shutil.copyfile(work / 'calls.tsv', args.out / 'calls.tsv')

        # Same byte size is insufficient: field widths and packing are ABI.
        for name, declaration in [
            ('fields', 'struct payload { int a, pad; char b; long c; };'),
            ('packed', 'struct __attribute__((packed)) payload { long a; char b; long c; };'),
            ('size', 'struct payload { long a; char b; long c, extra; };'),
        ]:
            (work / 'bad.c').write_text(SOURCE.replace(DECLARATION, declaration))
            run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'bad.c', '-o', work / 'bad.bc')
            units('bad.bc')
            result = run(*command, ok=False)
            assert result.returncode and 'component unit ABI mismatch: shared' in result.stderr, result.stderr
            (args.out / (name + '-refusal.log')).write_text(result.stderr)
        units()
        run(*command)
        # The real native cut records these calls as imports. After ordinary
        # LLVM type remapping, local member restoration must preserve byval ABI.
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('first\t1000\nsecond\t2000\nshared\t3000\n')
        native.write_text('first\nsecond\nshared\n')
        run(splitter, '--input', work / 'source.bc', '--out', work / 'cut', '--count', '3',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
        assert {row['function'] for row in rows} == {'first', 'second', 'shared'}
        table.write_text('function\tunit\n' + ''.join(row['function'] + '\t' + row['unit'] + '\n' for row in rows))
        run(*command, '--native-addresses', addresses, '--native-btf-functions', native)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'cut-linked.ll')
        graph = (work / 'calls.tsv').read_text()
        assert graph.count('\tshared\tcompiled_direct\n') == 2
        shutil.copyfile(work / 'calls.tsv', args.out / 'cut-calls.tsv')
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'cut.so')
        library = ctypes.CDLL(str(work / 'cut.so'))
        for name, offset in [('first', 8), ('second', 26)]:
            entry = getattr(library, name)
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            for value in [-101, -1, 0, 1, 101]:
                assert entry(value) == 6 * value + offset
    print('LK_UNIT_TYPES_HOST_PASS equivalent Clang byval and actual U-cut units merged; 20 native result cases; incompatible fields/packing/size refused; KVM unmeasured')


if __name__ == '__main__':
    main()
