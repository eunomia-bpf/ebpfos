#!/usr/bin/env python3
"""Link real C++-emitted entry metadata without Python IR parsing (host only)."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile


FIXTURE = '''
static __attribute__((noinline)) long shared(long x) { return x + 7; }
__attribute__((noinline)) long first(long x) { return shared(x) + shared(x + 1) + 1; }
__attribute__((noinline)) long second(long x) { return shared(x) + 2; }
long unrelated(long x) { return x * 3; }
'''


def run(*args, ok=True, **kwargs):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True, **kwargs)
    if ok and result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--entry-plugin', type=Path, required=True)
    args = parser.parse_args()
    linker, plugin = args.linker.resolve(), args.entry_plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='lk-cpp-entries-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(FIXTURE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'native.o')
        run('pahole', '-J', work / 'native.o')
        (work / 'cohort').write_text('shared\nfirst\nsecond\nunrelated\n')
        env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(work / 'native.o'),
               'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'source.bc'),
               'EBPFOS_ROUTE_COHORT': str(work / 'cohort')}
        env.pop('EBPFOS_ROUTE_SYMBOL', None)
        report = json.loads(run('opt', '-load-pass-plugin=' + str(plugin),
            '-passes=ebpfos-route-entry,verify', work / 'source.bc',
            '-o', work / 'entries.bc', env=env).stdout)
        assert all('entry' in report[name] for name in ('shared', 'first', 'second', 'unrelated'))
        manifest = {'components': [{'id': 'selected',
                    'member_functions': ['shared', 'first', 'second'],
                    'exports': [{'symbol': 'first'}, {'symbol': 'second'}], 'imports': []},
                   {'id': 'other', 'member_functions': ['unrelated'],
                    'exports': [{'symbol': 'unrelated'}], 'imports': []}]}
        manifest_file = work / 'manifest.json'
        manifest_file.write_text(json.dumps(manifest))
        command = [linker, '--manifest', manifest_file, '--component', 'selected',
                   '--input', work / 'entries.bc', '--out', work / 'linked.bc',
                   '--graph', work / 'graph.tsv', '--layout', work / 'layout.tsv']
        # Extraction before entry selection remains a callable-member library.
        # Its metadata must not advertise entry definitions removed by cloning.
        run(*command)
        ir = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        definitions = [line for line in ir.splitlines() if line.startswith('define ')]
        assert not any('@' + report[name]['entry'] + '(' in line
                       for name in ('first', 'second') for line in definitions)
        assert '!ebpfos.route.entries' not in ir
        table = work / 'entries.tsv'
        (work / 'static.txt').write_text('shared\n')
        run(*command, '--compiled-entries', '--entries-out', table, '--static-members', work / 'static.txt')
        expected = {'first': report['first']['entry'], 'second': report['second']['entry']}
        rows = [line.split('\t') for line in table.read_text().splitlines()]
        assert rows[0] == ['symbol', 'entry', 'policy']
        assert {row[0]: row[1] for row in rows[1:]} == expected
        ir = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        definitions = [line for line in ir.splitlines() if line.startswith('define ')]
        for symbol in ('first', 'second'):
            assert sum('@' + expected[symbol] + '(' in line for line in definitions) == 1
        assert sum('@shared(' in line for line in definitions) == 1
        assert report['shared']['entry'] not in ir and report['unrelated']['entry'] not in ir
        assert not any('@unrelated(' in line for line in definitions)
        assert ir.count('!ebpfos.route.entry ') == 2
        assert 'first\tshared\tcompiled_direct' in (work / 'graph.tsv').read_text()
        assert (work / 'graph.tsv').read_text().count('first\tshared\tcompiled_direct') == 2
        assert 'second\tshared\tcompiled_direct' in (work / 'graph.tsv').read_text()
        layout = {row['function']: row for row in csv.DictReader(
                  (work / 'layout.tsv').open(), delimiter='\t')}
        assert layout['shared']['entry_programs'] == '2'
        # Ordinary BPF codegen must retain one ELF member body, despite two
        # caller entries and repeated call sites. Loaded duplication is not
        # established by this host check.
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc',
            '-o', work / 'linked.o')
        elf = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols',
                             work / 'linked.o').stdout)[0]
        symbols = [row['Symbol'] for row in elf['Symbols']
                   if row['Symbol']['Type']['Name'] == 'Function']
        assert sum(row['Name']['Name'] == 'shared' for row in symbols) == 1
        assert next(row for row in symbols if row['Name']['Name'] == 'shared')['Binding']['Name'] == 'Local'
        for name in expected.values():
            row = next(row for row in symbols if row['Name']['Name'] == name)
            assert row['Binding']['Name'] == 'Global' and row['Section']['Name'] == '.text.ebpfos.entry'
        # Native host invocation checks preservation of the generated C entry
        # ABI and member bodies; it establishes no kernel execution/admission.
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'linked.so')
        lib = ctypes.CDLL(str(work / 'linked.so'))
        for symbol, result in (('first', 218), ('second', 110)):
            fn = getattr(lib, expected[symbol])
            fn.argtypes, fn.restype = [ctypes.c_long], ctypes.c_long
            assert fn(101) == result
        # A published source member may use caller-context verification; the
        # generated entry itself remains global and must not become a member.
        (work / 'static.txt').write_text('shared\nfirst\n')
        run(*command, '--compiled-entries', '--entries-out', table, '--static-members', work / 'static.txt')
        assert ['first', expected['first'], 'static'] in [line.split('\t') for line in table.read_text().splitlines()]
        # Internal members need no independently emitted/publishable C entry.
        (work / 'cohort').write_text('first\nsecond\nunrelated\n')
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-route-entry,verify',
            work / 'source.bc', '-o', work / 'entries.bc', env=env)
        run(*command, '--compiled-entries', '--entries-out', table, '--static-members', work / 'static.txt')
        assert {line.split('\t')[0] for line in table.read_text().splitlines()[1:]} == {'first', 'second'}
        # Entry emission may have refused a native ABI. A partial entry cohort
        # must not silently become a complete manifest export package.
        (work / 'cohort').write_text('first\nunrelated\n')
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-route-entry,verify',
            work / 'source.bc', '-o', work / 'entries.bc', env=env)
        failure = run(*command, '--compiled-entries', ok=False)
        assert failure.returncode and 'compiled entry missing for export: second' in failure.stderr
    print('LK_CPP_ENTRIES_HOST_PASS two compiled exports, one LLVM/BPF ELF shared body, ABI preserved, stale metadata removed')


if __name__ == '__main__':
    main()
