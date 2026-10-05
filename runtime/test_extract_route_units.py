#!/usr/bin/env python3
"""Check that route cuts retain callback targets set outside the root."""

import argparse
import csv
from pathlib import Path
import subprocess
import tempfile

from extract_route_units import extract


def run(*args):
    return subprocess.check_output(list(map(str, args)), text=True,
                                   stderr=subprocess.STDOUT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--indirect-plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='route-cut-') as directory:
        out = Path(directory)
        source = out / 'source.c'
        source.write_text('''
typedef int (*callback)(int);
extern int native_target(int);
callback current;
void install(void) { current = native_target; }
int predicate(int value) { return value > 0; }
int route_root(int value) { return predicate(value) + current(value); }
''')
        bitcode = out / 'source.bc'
        run('clang', '-O0', '-g', '-emit-llvm', '-c', source, '-o', bitcode)
        btf, addresses = out / 'btf.txt', out / 'addresses.tsv'
        btf.write_text('native_target\npredicate\n')
        addresses.write_text('native_target 1000\npredicate 2000\n')
        control = out / 'control'
        run(args.splitter.resolve(), '--input', bitcode, '--out', control,
            '--cut-native-callees', '--native-btf-functions', btf,
            '--native-addresses', addresses)
        rows = list(csv.DictReader((control / 'functions.tsv').open(), delimiter='\t'))
        root = next(row for row in rows if row['function'] == 'route_root')
        selection = out / 'selection.txt'
        selection.write_text(root['id'] + '\n')
        denied = out / 'denied.tsv'
        denied.write_text('id\tcallee\n' + root['id'] + '\tpredicate\n')
        run(args.splitter.resolve(), '--input', bitcode, '--out', control,
            '--selection-file', selection, '--cut-native-callees',
            '--native-btf-functions', btf, '--native-addresses', addresses)
        candidate = out / 'candidate'
        extract(bitcode, candidate, selection, args.splitter,
                args.indirect_plugin, btf, addresses, denied)
        unit = Path('units') / (root['id'] + '.bc')
        old = run('llvm-dis', control / unit, '-o', '-')
        new = run('llvm-dis', candidate / unit, '-o', '-')
        assert '!"native_target"' not in old
        assert '!ebpfos.indirect.targets' in new
        assert '!"native_target"' in new
        assert 'define dso_local void @install' not in new
        assert 'define dso_local i32 @predicate' not in old
        assert 'define dso_local i32 @predicate' in new
        assert not (candidate / 'indirect-candidates.bc').exists()
        print('PASS: callbacks survive a route cut; whole-LTO temporary removed')


if __name__ == '__main__':
    main()
