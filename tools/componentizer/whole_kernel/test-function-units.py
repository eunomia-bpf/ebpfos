#!/usr/bin/env python3
"""Per-function/source-closure extraction and compiled linking; host only."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
__attribute__((noinline)) long leaf(long x) { return x * 3 + 7; }
extern long alternate(long) __attribute__((alias("leaf")));
__attribute__((noinline)) long middle(long x) { return alternate(x) - 2; }
__attribute__((noinline)) long root(long x) { return middle(x) + leaf(x + 1); }
'''
DRIVER = '''
extern long root(long);
int main(void) {
  for (long x = -100; x <= 100; ++x) if (root(x) != 6*x+15) return 1;
  return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('splitter', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        assert result.returncode == 0, logs[-1]
        return result.stdout

    with tempfile.TemporaryDirectory(prefix='function-units-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        (work / 'driver.c').write_text(DRIVER)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', work / 'driver.c', work / 'source.bc', '-o', work / 'oracle')
        run(work / 'oracle')
        command = [args.splitter.resolve(), '--input', work / 'source.bc']
        run(*command, '--out', work / 'units')
        rows = list(csv.DictReader((work / 'units/functions.tsv').open(), delimiter='\t'))
        ids = {row['function']: row['id'] for row in rows}
        assert set(ids) == {'leaf', 'middle', 'root'}
        for row in rows:
            assert row['closure_defs'] == '1'
            listing = run('llvm-dis', row['unit'], '-o', '-')
            assert listing.count('define ') == 1
            run('opt', '-passes=verify', row['unit'], '-disable-output')
        middle = next(row for row in rows if row['function'] == 'middle')
        assert middle['internal_callees'] == ids['leaf']
        (work / 'members').write_text('leaf\nmiddle\nroot\n')
        run(args.linker.resolve(), '--units', work / 'units/functions.tsv',
            '--members', work / 'members', '--out', work / 'linked.bc', '--graph', work / 'calls.tsv')
        graph = list(csv.DictReader((work / 'calls.tsv').open(), delimiter='\t'))
        assert len(graph) == 3 and all(row['kind'] == 'compiled_direct' for row in graph)
        run('clang', work / 'driver.c', work / 'linked.bc', '-o', work / 'linked')
        run(work / 'linked')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o')
        (work / 'selection').write_text(ids['root'] + '\n')
        run(*command, '--out', work / 'closure', '--closure', '--selection-file', work / 'selection')
        closure = next(row for row in csv.DictReader((work / 'closure/functions.tsv').open(), delimiter='\t')
                       if row['function'] == 'root')
        assert closure['closure_defs'] == '3'
        run('opt', '-passes=verify', closure['unit'], '-disable-output')
        run('clang', work / 'driver.c', closure['unit'], '-o', work / 'closure-oracle')
        run(work / 'closure-oracle')
    print('FUNCTION_UNITS_HOST_PASS alias canonicalization, one body/unit, full closure, three compiled calls, BPF codegen; 201 inputs per form; KVM unmeasured')


if __name__ == '__main__':
    main()
