#!/usr/bin/env python3
"""Actual C++ typed exports/admission roots in a linked object; host only."""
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
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--plugins', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker, splitter, plugins = [p.resolve() for p in (args.linker, args.splitter, args.plugins)]
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-admission-units-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('first\t1000\nsecond\t2000\nshared\t3000\n')
        native.write_text('first\nsecond\nshared\n')
        run(splitter, '--input', work / 'source.bc', '--out', work / 'cut', '--count', '3',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
        units = []
        for row in rows:
            name = row['function']
            output = work / (name + '.bc')
            env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': name,
                   'EBPFOS_ROUTE_BTF': str(work / 'image.o'), 'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'source.bc')}
            env.pop('EBPFOS_ROUTE_COHORT', None)
            run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
                '-passes=ebpfos-route-entry,verify', row['unit'], '-o', output, env=env)
            run('opt', '-load-pass-plugin=' + str(plugins / 'route_publish.so'),
                '-passes=ebpfos-route-publish-entry,verify', output, '-o', output, env=env)
            units.append((name, output))
        table, manifest = work / 'units.tsv', work / 'manifest.json'
        table.write_text('function\tunit\n' + ''.join(name + '\t' + str(path) + '\n' for name, path in units))
        manifest.write_text(json.dumps({'components': [{'id': 'selected', 'member_functions': ['first', 'second', 'shared'],
            'exports': [{'symbol': 'first'}, {'symbol': 'second'}], 'imports': []}]}))
        command = [linker, '--manifest', manifest, '--component', 'selected', '--units', table,
                   '--compiled-entries', '--out', work / 'linked.bc', '--graph', args.out / 'calls.tsv',
                   '--layout', args.out / 'layout.tsv', '--entries-out', args.out / 'entries.tsv',
                   '--entry-pairs-out', args.out / 'entry-pairs.tsv',
                   '--native-addresses', addresses, '--native-btf-functions', native]
        run(*command)
        run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
        run('llvm-dis', work / 'linked.bc', '-o', args.out / 'linked.ll')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o')
        symbols = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols', work / 'linked.o').stdout)[0]['Symbols']
        assert sum(item['Symbol']['Name']['Name'] == 'shared' and
                   item['Symbol']['Type']['Name'] == 'Function' for item in symbols) == 1
        lib = ctypes.CDLL('libbpf.so.1')
        lib.bpf_object__open_file.argtypes, lib.bpf_object__open_file.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
        lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
        lib.bpf_object__next_program.argtypes, lib.bpf_object__next_program.restype = [ctypes.c_void_p, ctypes.c_void_p], ctypes.c_void_p
        lib.bpf_program__name.argtypes, lib.bpf_program__name.restype = [ctypes.c_void_p], ctypes.c_char_p
        lib.bpf_program__section_name.argtypes, lib.bpf_program__section_name.restype = [ctypes.c_void_p], ctypes.c_char_p
        lib.bpf_object__close.argtypes = [ctypes.c_void_p]
        obj = lib.bpf_object__open_file(os.fsencode(work / 'linked.o'), None)
        assert not lib.libbpf_get_error(obj)
        programs, program = {}, None
        while True:
            program = lib.bpf_object__next_program(obj, program)
            if not program:
                break
            programs[lib.bpf_program__name(program).decode()] = lib.bpf_program__section_name(program).decode()
        lib.bpf_object__close(obj)
        (args.out / 'programs.json').write_text(json.dumps(programs, indent=2) + '\n')
        assert len(programs) == 2 and set(programs.values()) == {'fentry/first', 'fentry/second'}, programs
        pairs = list(csv.DictReader((args.out / 'entry-pairs.tsv').open(), delimiter='\t'))
        entries = list(csv.DictReader((args.out / 'entries.tsv').open(), delimiter='\t'))
        assert {p['symbol']: p['entry'] for p in pairs} == {p['symbol']: p['entry'] for p in entries}
        assert {p['symbol'] for p in pairs} == {'first', 'second'}
        assert {p['entry'] for p in pairs} == set(programs)
        assert len({p['typed_entry'] for p in pairs}) == 2
        layout = {r['function']: r for r in csv.DictReader((args.out / 'layout.tsv').open(), delimiter='\t')}
        assert layout['shared']['entry_programs'] == '2'
        graph = list(csv.DictReader((args.out / 'calls.tsv').open(), delimiter='\t'))
        for pair in pairs:
            assert {'caller': pair['entry'], 'callee': pair['typed_entry'], 'kind': 'compiled_direct'} in graph
            assert {'caller': pair['typed_entry'], 'callee': pair['symbol'], 'kind': 'compiled_direct'} in graph
        # Inspect actual emitted BTF with libbpf, including retained arg names.
        class BTFType(ctypes.Structure):
            _fields_ = [('name', ctypes.c_uint32), ('info', ctypes.c_uint32), ('type', ctypes.c_uint32)]
        lib.btf__parse.argtypes, lib.btf__parse.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
        lib.btf__find_by_name_kind.argtypes, lib.btf__find_by_name_kind.restype = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int
        lib.btf__type_by_id.argtypes, lib.btf__type_by_id.restype = [ctypes.c_void_p, ctypes.c_uint32], ctypes.POINTER(BTFType)
        lib.btf__resolve_size.argtypes, lib.btf__resolve_size.restype = [ctypes.c_void_p, ctypes.c_uint32], ctypes.c_longlong
        lib.btf__name_by_offset.argtypes, lib.btf__name_by_offset.restype = [ctypes.c_void_p, ctypes.c_uint32], ctypes.c_char_p
        lib.btf__free.argtypes = [ctypes.c_void_p]
        btf = lib.btf__parse(os.fsencode(work / 'linked.o'), None)
        assert not lib.libbpf_get_error(btf)
        for pair in pairs:
            for key, return_size, name in [('entry', 4, 'ctx'), ('typed_entry', 8, None)]:
                ident = lib.btf__find_by_name_kind(btf, pair[key].encode(), 12)
                assert ident > 0, (key, pair)
                function = lib.btf__type_by_id(btf, ident).contents
                assert function.info & 0xffff == 1  # BTF_FUNC_GLOBAL
                prototype = lib.btf__type_by_id(btf, function.type)
                assert prototype.contents.info & 0xffff == 1
                assert lib.btf__resolve_size(btf, prototype.contents.type) == return_size
                param = ctypes.cast(ctypes.addressof(prototype.contents) + ctypes.sizeof(BTFType), ctypes.POINTER(ctypes.c_uint32))
                argument = lib.btf__name_by_offset(btf, param[0]).decode()
                assert argument and (name is None or argument == name)
        lib.btf__free(btf)
        shutil.copyfile(work / 'linked.o', args.out / 'linked.o')
        # Select caller-context policy for source members while keeping the
        # C-facing export global and the tracing root in its original section.
        static = work / 'static.txt'
        static.write_text('first\nshared\n')
        run(*command, '--static-members', static)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'static.o')
        btf = lib.btf__parse(os.fsencode(work / 'static.o'), None)
        assert not lib.libbpf_get_error(btf)
        for name, linkage in [('first', 0), ('shared', 0), ('second', 1),
                              *[(p['typed_entry'], 1) for p in pairs]]:
            ident = lib.btf__find_by_name_kind(btf, name.encode(), 12)
            assert ident > 0 and lib.btf__type_by_id(btf, ident).contents.info & 0xffff == linkage
        lib.btf__free(btf)
        shutil.copyfile(work / 'static.o', args.out / 'static.o')
        (args.out / 'static-entries.tsv').write_text((args.out / 'entries.tsv').read_text())
        run(*command)
        run('clang', '-shared', '-fPIC', work / 'linked.bc', '-o', work / 'linked.so')
        library = ctypes.CDLL(str(work / 'linked.so'))
        for pair in pairs:
            entry = getattr(library, pair['typed_entry'])
            entry.argtypes, entry.restype = [ctypes.c_long], ctypes.c_long
            root = getattr(library, pair['entry'])
            root.argtypes, root.restype = [ctypes.c_void_p], ctypes.c_int
            for value in [-101, -1, 0, 1, 1 << 40]:
                expected = 2 * value + 16 if pair['symbol'] == 'first' else value + 9
                assert entry(value) == expected
                frame = (ctypes.c_uint64 * 1)(value)
                assert root(frame) == 0
        # Whole-module re-extraction uses the same pairing as unit assembly.
        whole = [linker, '--manifest', manifest, '--component', 'selected', '--compiled-entries',
                 '--input', work / 'linked.bc', '--out', work / 'whole.bc',
                 '--graph', args.out / 'whole-calls.tsv', '--entry-pairs-out', args.out / 'whole-pairs.tsv']
        run(*whole)
        assert list(csv.DictReader((args.out / 'whole-pairs.tsv').open(), delimiter='\t')) == pairs
        # A stale root contract must not silently pair with a different export.
        original = dict(units)['first']
        ir = run('llvm-dis', original, '-o', '-').stdout.splitlines()
        header = next(i for i, line in enumerate(ir) if line.startswith('define ') and '@ebpfos_program(' in line)
        old = ir[header].split('!ebpfos.route.admission ', 1)[1].split()[0]
        record = next(line for line in ir if line.startswith(old + ' = '))
        ir[header] = ir[header].replace('!ebpfos.route.admission ' + old, '!ebpfos.route.admission !9999999')
        ir.append(record.replace(old + ' = ', '!9999999 = ', 1).replace('!{i64 1,', '!{i64 2,', 1))
        (work / 'stale.ll').write_text('\n'.join(ir) + '\n')
        run('llvm-as', work / 'stale.ll', '-o', work / 'stale.bc')
        run('opt', '-passes=verify', work / 'stale.bc', '-disable-output')
        table.write_text('function\tunit\n' + ''.join(name + '\t' + str(work / 'stale.bc' if name == 'first' else path) + '\n' for name, path in units))
        refused = run(*command, ok=False)
        assert refused.returncode and 'compiled admission/export mismatch:' in refused.stderr, refused.stderr
        (args.out / 'stale-refusal.log').write_text(refused.stderr)
    print('LK_ADMISSION_UNITS_HOST_PASS two stock admission roots in one ELF; typed exports and shared source member preserved; KVM unmeasured')


if __name__ == '__main__':
    main()
