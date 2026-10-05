#!/usr/bin/env python3
"""C++ native-state binding before unit merging; host diagnostics only."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
long state = 7;
long first(long x) { return x + *(volatile long *)&state; }
long second(long x) { return x - *(volatile long *)&state; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--globals-plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker, splitter, plugin = [p.resolve() for p in
                               (args.linker, args.splitter, args.globals_plugin)]
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-unit-passes-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        (work / 'members.txt').write_text('first\nsecond\n')
        table = work / 'units.tsv'
        table.write_text('function\tunit\nfirst\tsource.bc\nsecond\tsource.bc\n')
        command = [linker, '--members', work / 'members.txt', '--units', table,
                   '--out', work / 'linked.bc', '--graph', args.out / 'calls.tsv']
        result = run(*command, ok=False)
        assert result.returncode and 'duplicate state needs binding: state' in result.stderr
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('first\t1000\nsecond\t2000\nstate\t3000\n')
        native.write_text('first\nsecond\n')
        env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses),
               'EBPFOS_ROUTE_BTF': str(work / 'image.o')}
        binding = ['--unit-pass-plugin', plugin, '--unit-passes', 'ebpfos-native-globals,verify']
        run(*command, *binding, env=env)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'source-linked.ll')
        # Actual U cut, retaining its input units. Binding runs inside the C++
        # linker, with no Python interpretation or regeneration of those units.
        run(splitter, '--input', work / 'source.bc', '--out', work / 'cut', '--count', '2',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
        assert {row['function'] for row in rows} == {'first', 'second'}
        before = {row['unit']: Path(row['unit']).read_bytes() for row in rows}
        table.write_text('function\tunit\n' + ''.join(row['function'] + '\t' + row['unit'] + '\n' for row in rows))
        run(*command, *binding, env=env)
        assert all(Path(path).read_bytes() == data for path, data in before.items())
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'cut-linked.ll')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o')
        symbols = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / 'linked.o').stdout)[0]['Symbols']
        state = [row['Symbol'] for row in symbols if row['Symbol']['Name']['Name'] == 'state']
        assert len(state) == 1 and state[0]['Section']['Name'] == 'Undefined', state
        libbpf = ctypes.CDLL('libbpf.so.1')
        libbpf.btf__parse.argtypes, libbpf.btf__parse.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
        libbpf.libbpf_get_error.argtypes, libbpf.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
        libbpf.btf__find_by_name_kind.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
        libbpf.btf__type_by_id.argtypes, libbpf.btf__type_by_id.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.POINTER(ctypes.c_uint)
        libbpf.btf__resolve_size.argtypes, libbpf.btf__resolve_size.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.c_longlong
        libbpf.btf__free.argtypes = [ctypes.c_void_p]
        btf = libbpf.btf__parse(os.fsencode(work / 'linked.o'), None)
        assert btf and not libbpf.libbpf_get_error(btf)
        ident = libbpf.btf__find_by_name_kind(btf, b'state', 14)  # BTF_KIND_VAR
        assert ident > 0
        description = libbpf.btf__type_by_id(btf, ident)
        assert description[3] == 2  # BTF_VAR_GLOBAL_EXTERN
        assert libbpf.btf__resolve_size(btf, description[2]) == ctypes.sizeof(ctypes.c_long)
        libbpf.btf__free(btf)
        (work / 'oracle.c').write_text('long state = 7;\n')
        run('clang', '-shared', '-fPIC', work / 'linked.bc', work / 'oracle.c', '-o', work / 'linked.so')
        library = ctypes.CDLL(str(work / 'linked.so'))
        live = ctypes.c_long.in_dll(library, 'state')
        for name in ('first', 'second'):
            entry = getattr(library, name)
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            for current in (-13, 0, 29):
                live.value = current
                for value in (-101, 0, 101):
                    assert entry(value) == (value + current if name == 'first' else value - current)
        # Symbols omitted from the matching native inventory remain owned data
        # and still require an explicit shared-state binding.
        addresses.write_text('first\t1000\nsecond\t2000\n')
        result = run(*command, *binding, env=env, ok=False)
        assert result.returncode and 'duplicate state needs binding: state' in result.stderr
        result = run(*command, '--unit-passes', 'lk-does-not-exist', ok=False)
        assert result.returncode and 'unknown pass name' in result.stderr
    print('LK_UNIT_PASSES_HOST_PASS C++ binding before merge; one typed native-state import; 18 live native results; unbound writable state refused; cached inputs unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
