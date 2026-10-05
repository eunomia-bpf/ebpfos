#!/usr/bin/env python3
"""Preserve actual C++ pointer-context policy through linking; host only."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile


SOURCE = '''
struct node { unsigned long value; struct node *next; };
__attribute__((noinline)) struct node *borrowed(struct node *p, int choose) {
    typedef struct node *local_pointer;
    local_pointer result = choose ? p : (void *)0;
    return result;
}
__attribute__((noinline)) long scalar(long x) { return x + 7; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'plugins', 'btf-versions', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    linker, plugins, btf = [p.resolve() for p in (args.linker, args.plugins, args.btf_versions)]
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-pointer-units-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        run(btf, '--btf', work / 'image.o', '--out', work / 'types.json')
        functions = json.loads((work / 'types.json').read_text())['functions']
        manifest = work / 'manifest.json'
        manifest.write_text(json.dumps({'components': [{'id': 'selected',
            'member_functions': ['borrowed', 'scalar'], 'exports': [
                {'symbol': symbol, 'btf': functions[symbol]} for symbol in ('borrowed', 'scalar')],
            'imports': []}]}))
        for symbol in ('borrowed', 'scalar'):
            env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': symbol,
                   'EBPFOS_ROUTE_BTF': str(work / 'image.o'),
                   'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'source.bc')}
            env.pop('EBPFOS_ROUTE_COHORT', None)
            output = work / (symbol + '.bc')
            run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
                '-passes=ebpfos-route-entry,verify', work / 'source.bc', '-o', output, env=env)
            run('opt', '-load-pass-plugin=' + str(plugins / 'route_publish.so'),
                '-passes=ebpfos-route-publish-entry,verify', output, '-o', output, env=env)
        units = work / 'units.tsv'
        units.write_text('function\tunit\nborrowed\tborrowed.bc\nscalar\tscalar.bc\n')
        pairs, layout = args.out / 'pairs.tsv', args.out / 'layout.tsv'
        common = [linker, '--manifest', manifest, '--component', 'selected']
        run(*common, '--units', units, '--compiled-entries', '--out', work / 'linked.bc',
            '--graph', args.out / 'calls.tsv', '--layout', layout,
            '--entry-pairs-out', pairs, '--public-api-out', args.out / 'public-api.tsv')
        rows = list(csv.DictReader(pairs.open(), delimiter='\t'))
        modes = {row['symbol']: row['entry_mode'] for row in rows}
        assert modes == {'borrowed': 'typed-pointer-context', 'scalar': 'typed-export'}
        policy = {row['function']: row['policy'] for row in csv.DictReader(layout.open(), delimiter='\t')}
        assert policy['borrowed'] == 'static' and policy['scalar'] == 'global'
        pointer = next(row for row in rows if row['symbol'] == 'borrowed')
        scalar = next(row for row in rows if row['symbol'] == 'scalar')
        assert policy[pointer['typed_entry']] == 'static'
        public = [row['symbol'] for row in csv.DictReader((args.out / 'public-api.tsv').open(), delimiter='\t')]
        maps = [row['symbol'] for row in csv.DictReader((args.out / 'public-api.tsv').open(), delimiter='\t')
                if row['kind'] == '.maps']
        assert len(maps) == 1 and maps[0].startswith('ebpfos_result')
        assert pointer['typed_entry'] not in public
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=' + ','.join(public), work / 'linked.bc', '-o', work / 'linked.bc')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o')
        elf = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / 'linked.o').stdout)[0]
        symbols = {row['Symbol']['Name']['Name']: row['Symbol'] for row in elf['Symbols']}
        assert symbols[pointer['typed_entry']]['Binding']['Name'] == 'Local'
        assert symbols['borrowed']['Binding']['Name'] == 'Local'
        assert symbols[scalar['typed_entry']]['Binding']['Name'] == 'Global'
        # C++ names the map as an ELF data export through internalization;
        # llvm.compiler.used retains it without splitting .maps sections.
        assert symbols[maps[0]]['Binding']['Name'] == 'Global'
        lib = ctypes.CDLL('libbpf.so.1')
        lib.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        lib.bpf_object__open_file.restype = ctypes.c_void_p
        lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
        lib.bpf_object__close.argtypes = [ctypes.c_void_p]
        obj = lib.bpf_object__open_file(bytes(work / 'linked.o'), None)
        assert obj and not lib.libbpf_get_error(obj)
        lib.bpf_object__close(obj)
        command = [*common, '--linked-object', work / 'linked.o', '--entry-pairs', pairs,
                   '--image-btf', work / 'image.o', '--plan-out', args.out / 'object-plan.json']
        run(*command)
        report = json.loads((args.out / 'object-plan.json').read_text())['linked_object_check']
        assert report['exports'] == 2 and report['pointer_context_exports'] == 1

        def changed(symbol, mode, reason):
            modified = [dict(row, entry_mode=mode) if row['symbol'] == symbol else row for row in rows]
            with pairs.open('w') as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
                writer.writeheader()
                writer.writerows(modified)
            failure = run(*command, ok=False)
            assert failure.returncode and reason in failure.stderr, failure.stderr

        changed('borrowed', 'typed-export', 'linked export lacks global function BTF')
        changed('scalar', 'typed-pointer-context', 'linked export lacks static function BTF')
        changed('borrowed', 'unknown', 'invalid or duplicate entry pair')
        with pairs.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    print('LK_POINTER_UNITS_HOST_PASS actual C++ pointer/scalar units, private pointer helper and source, retained BTF map, unchanged image/manifest contracts; KVM unmeasured')


if __name__ == '__main__':
    main()
