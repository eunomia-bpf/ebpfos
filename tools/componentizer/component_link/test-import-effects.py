#!/usr/bin/env python3
"""Clang call effects across linked component imports; host diagnostics only."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


SOURCE = '''
extern __attribute__((const)) long imported(long);
__attribute__((const, noinline)) long middle(long x) { return imported(x); }
__attribute__((noinline)) long first(long x) {
    middle(x);
    return middle(x);
}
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

    def interface(symbol):
        return {'symbol': symbol, 'btf': [{'prototype': '["fn","long",["long"]]', 'type_versions': {}}]}

    with tempfile.TemporaryDirectory(prefix='lk-import-effects-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-g', '-O0', '-Xclang', '-disable-O0-optnone', '-emit-llvm', '-c',
            work / 'source.c', '-o', work / 'source.bc')
        run('llvm-dis', work / 'source.bc', '-o', args.out / 'source.ll')
        manifest = work / 'manifest.json'
        manifest.write_text(json.dumps({'components': [
            {'id': 'caller', 'member_functions': ['first', 'middle'],
             'exports': [interface('first')], 'imports': [interface('imported')]},
            {'id': 'callee', 'member_functions': ['imported'],
             'exports': [interface('imported')], 'imports': []},
        ]}))
        common = [linker, '--manifest', manifest, '--component', 'caller', '--entry', 'first']

        def check(label, source_args, component=True):
            linked = work / (label + '-linked.bc')
            run(*common, *source_args, '--out', linked, '--graph', work / (label + '-before.tsv'))
            run('llvm-dis', linked, '-o', args.out / (label + '-linked.ll'))
            run('opt', '-passes=default<O2>,verify', linked, '-o', work / (label + '-optimized.bc'))
            run('llvm-dis', work / (label + '-optimized.bc'), '-o', args.out / (label + '-optimized.ll'))
            # Ask the C++ linker to inventory the optimized module. Tests do
            # not infer surviving calls from debug text or metadata strings.
            run(*common, '--input', work / (label + '-optimized.bc'),
                '--out', work / (label + '-checked.bc'), '--graph', work / (label + '-after.tsv'))
            for phase in ('before', 'after'):
                graph = work / (label + '-' + phase + '.tsv')
                shutil.copyfile(graph, args.out / graph.name)
                rows = list(csv.DictReader(graph.open(), delimiter='\t'))
                expected = 2 if component or phase == 'before' else 1
                assert sum(row['caller'] == 'first' and row['callee'] == 'middle' for row in rows) == expected, rows
                assert sum(row['caller'] == 'middle' and row['callee'] == 'imported' and
                           row['kind'] == ('component_entry_pending' if component else 'import_boundary')
                           for row in rows) == 1, rows

        check('source', ['--input', work / 'source.bc'])
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('first\t1000\nmiddle\t2000\nimported\t3000\n')
        native.write_text('first\nmiddle\nimported\n')
        run(splitter, '--input', work / 'source.bc', '--out', work / 'cut', '--count', '2',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
        assert {row['function'] for row in rows} == {'first', 'middle'}
        table = work / 'units.tsv'
        table.write_text('function\tunit\n' + ''.join(row['function'] + '\t' + row['unit'] + '\n' for row in rows))
        check('cut', ['--units', table, '--native-addresses', addresses, '--native-btf-functions', native])
        # Without a resolved component edge, Clang's native const contract
        # remains valid and the optimizer can still discard the unused call.
        value = json.loads(manifest.read_text())
        value['components'].pop()
        manifest.write_text(json.dumps(value))
        check('native', ['--input', work / 'source.bc'], component=False)
    print('LK_IMPORT_EFFECTS_HOST_PASS source and actual U-cut member calls survive LLVM O2; typed component import preserved; KVM unmeasured')


if __name__ == '__main__':
    main()
