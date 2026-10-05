#!/usr/bin/env python3
"""C++ unit assembly with real U cut and R entries; host diagnostics only."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


SOURCE = '''
static __attribute__((noinline)) long shared(long x) { return x + 7; }
__attribute__((noinline)) long first(long x) { return shared(x) + shared(x + 1) + 1; }
__attribute__((noinline)) long second(long x) { return shared(x) + 2; }
long unrelated(long x) { return x * 3; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--entry-plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    linker, splitter, plugin = [path.resolve() for path in
                               (args.linker, args.splitter, args.entry_plugin)]
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-cpp-units-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('first\t1000\nsecond\t2000\nshared\t3000\nunrelated\t4000\n')
        native.write_text('first\nsecond\nshared\nunrelated\n')
        run(splitter, '--input', work / 'source.bc', '--out', work / 'cut', '--count', '4',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
        prepared = []
        for row in rows:
            symbol = row['function']
            if symbol == 'unrelated':
                continue
            output = work / (symbol + '.bc')
            env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(work / 'image.o'),
                   'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'source.bc'), 'EBPFOS_ROUTE_SYMBOL': symbol}
            env.pop('EBPFOS_ROUTE_COHORT', None)
            report = json.loads(run('opt', '-load-pass-plugin=' + str(plugin),
                '-passes=ebpfos-route-entry,verify', row['unit'], '-o', output, env=env).stdout)
            assert report[symbol]['entry'] == 'ebpfos_function_entry'
            prepared.append((symbol, output.name))
        table = work / 'units.tsv'

        def units(values):
            table.write_text('function\tunit\n' + ''.join(name + '\t' + str(path) + '\n' for name, path in values))

        units(prepared)
        manifest = work / 'manifest.json'
        manifest.write_text(json.dumps({'components': [{'id': 'selected',
            'member_functions': ['first', 'second', 'shared'],
            'exports': [{'symbol': 'first'}, {'symbol': 'second'}], 'imports': []}]}))
        command = [linker, '--manifest', manifest, '--component', 'selected', '--units', table,
                   '--compiled-entries', '--out', work / 'linked.bc', '--graph', work / 'calls.tsv',
                   '--layout', work / 'layout.tsv', '--entries-out', work / 'entries.tsv',
                   '--native-addresses', addresses, '--native-btf-functions', native]
        run(*command)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        ir = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        (work / 'linked.ll').write_text(ir)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / 'linked.ll').write_text(ir)
        assert 'inttoptr (i64 12288 to ptr)' not in ir
        assert 'ebpfos.indirect.targets' not in ir
        entries = {row['symbol']: row['entry'] for row in
                   csv.DictReader((work / 'entries.tsv').open(), delimiter='\t')}
        assert set(entries) == {'first', 'second'} and len(set(entries.values())) == 2
        assert 'ebpfos_function_entry' not in ir
        graph = (work / 'calls.tsv').read_text()
        assert graph.count('first\tshared\tcompiled_direct') == 2
        assert graph.count('second\tshared\tcompiled_direct') == 1
        layout = {row['function']: row for row in csv.DictReader((work / 'layout.tsv').open(), delimiter='\t')}
        assert layout['shared']['entry_programs'] == '2'
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o')
        elf = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / 'linked.o').stdout)[0]
        symbols = [item['Symbol'] for item in elf['Symbols'] if item['Symbol']['Type']['Name'] == 'Function']
        assert sum(item['Name']['Name'] == 'shared' for item in symbols) == 1
        assert len(symbols) == 5  # Three members and two compiled entries.
        for name in ('entries.tsv', 'calls.tsv', 'layout.tsv', 'linked.o'):
            shutil.copyfile(work / name, work / ('typed-' + name))
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'linked.so')
        library = ctypes.CDLL(str(work / 'linked.so'))
        for symbol, expected in (('first', 218), ('second', 110)):
            entry = getattr(library, entries[symbol])
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            assert entry(101) == expected
        (work / 'static.txt').write_text('shared\n')
        run(*command, '--static-members', work / 'static.txt')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'static.o')
        static_elf = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / 'static.o').stdout)[0]
        assert next(item['Symbol'] for item in static_elf['Symbols'] if item['Symbol']['Name']['Name'] == 'shared')['Binding']['Name'] == 'Local'

        def refused(reason, *extra):
            failure = run(*command, *extra, ok=False)
            assert failure.returncode and reason in failure.stderr, failure.stderr

        refused('units replaces input', '--input', work / 'source.bc')
        units(prepared[:-1])
        refused('missing member unit:')
        units(prepared + [prepared[0]])
        refused('missing or duplicate member unit:')
        units(prepared)
        original = addresses.read_text()
        addresses.write_text(original.replace('shared\t3000', 'shared\t3001'))
        refused('component member address identity mismatch or unavailable: shared')
        addresses.write_text('first\t1000\nsecond\t2000\n')
        refused('component member address identity mismatch or unavailable: shared')
        addresses.write_text(original)

        # Changed source signatures must not be reconciled by opaque pointers.
        (work / 'bad.c').write_text('long shared(int x) { return x + 7; }')
        run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'bad.c', '-o', work / 'bad.bc')
        units([(name, 'bad.bc' if name == 'shared' else path) for name, path in prepared])
        refused('component unit ABI mismatch: shared')

        # Mutable state duplicated by per-function source extraction cannot be
        # renamed into distinct BPF maps silently. It needs a shared binding.
        (work / 'state.c').write_text('volatile long state = 1;\n' + SOURCE.replace('return shared(x)', 'return state + shared(x)'))
        run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'state.c', '-o', work / 'state.bc')
        units([(name, 'state.bc') for name, _ in prepared])
        command_without_entries = [arg for arg in command if arg != '--compiled-entries']
        failure = run(*command_without_entries, ok=False)
        assert failure.returncode and 'duplicate state needs binding: state' in failure.stderr
        units(prepared)
        run(*command)
        # S/R's context entries have their own structured metadata and keep
        # their actual program ABI/section. This is an LLVM fixture, not a
        # hand-written kernel component or native argument transport.
        (work / 'context.c').write_text(SOURCE + '\n__attribute__((used)) int ebpfos_function_entry(void *ctx) { return first(*(long *)ctx); }\n')
        run('clang', '-g', '-O1', '-emit-llvm', '-S', work / 'context.c', '-o', work / 'context.ll')
        lines = (work / 'context.ll').read_text().splitlines()
        for index, line in enumerate(lines):
            if line.startswith('define ') and '@ebpfos_function_entry(' in line:
                assert line.endswith(' {')
                lines[index] = line[:-2].replace(' !dbg ', ' section "raw_tracepoint" !dbg ') + ' !ebpfos.route.context.entry !1000000 {'
        lines.extend(['!ebpfos.route.context.entries = !{!1000000}',
                      '!1000000 = !{i64 1, !"ebpfos_function_entry", !"first"}'])
        (work / 'context.ll').write_text('\n'.join(lines) + '\n')
        run('llvm-as', work / 'context.ll', '-o', work / 'context.bc')
        units([(name, 'context.bc' if name == 'first' else path) for name, path in prepared])
        manifest.write_text(json.dumps({'components': [{'id': 'selected',
            'member_functions': ['first', 'second', 'shared'],
            'exports': [{'symbol': 'first'}], 'imports': []}]}))
        run(*command)
        context_ir = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        assert '!ebpfos.route.context.entries' in context_ir and '!ebpfos.route.entries' not in context_ir
        assert 'ebpfos_function_entry' not in context_ir
        assert 'section "raw_tracepoint"' in context_ir
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'context.o')
        (work / 'context-linked.ll').write_text(context_ir)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            for path in work.iterdir():
                if path.is_file() and path.suffix not in ('.so', '.bc'):
                    shutil.copyfile(path, args.out / path.name)
            (args.out / 'controls.log').write_text('\n'.join(logs))
    print('LK_CPP_UNITS_HOST_PASS actual per-function U/R units; 3 members, 2 entries, one shared ELF body; native ABI preserved; stale identity/ABI/state refused')


if __name__ == '__main__':
    main()
