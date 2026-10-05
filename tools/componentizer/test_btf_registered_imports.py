#!/usr/bin/env python3
"""Recover registered native import types without dropping source annotations."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from test_btf_imports import ROOT, SOURCE, run
from test_btf_kfunc_marker import tags
from test_elf_types import sections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='btf-registered-import-') as directory:
        work = Path(directory)
        source = work / 'source.c'
        source.write_text(SOURCE)
        # Fixed native fixture: registration describes the function, whereas
        # the parameter/value/unknown markers describe unsupported contracts.
        native_source = work / 'native.c'
        native_source.write_text('''
struct child { unsigned long value; struct child *next; };
#ifndef MARKER
#define MARKER "bpf_kfunc"
#endif
#ifdef PARAMETER_MARKER
#define IMPORT_ARG __attribute__((btf_decl_tag("bpf_kfunc")))
#else
#define IMPORT_ARG
#endif
__attribute__((btf_decl_tag(MARKER)))
struct child *native_import(struct child *p IMPORT_ARG) { return p->next; }
const struct child *native_const(const struct child *p) { return p->next; }
struct child *native_tag(const struct child __attribute__((btf_type_tag("borrowed"))) *p) { return p->next; }
''')
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs',
                    'core', 'irreader', 'bitwriter').stdout.split()
        library = ROOT / '.build/libbpf-syscall-probe/build'
        inspector = work / 'inspect'
        run('clang++', ROOT / 'tools/componentizer/test_btf_type_ir.cpp',
            '-I', ROOT / 'kernel/tools/lib', '-L', library, '-lbpf',
            '-Wl,-rpath,' + str(library), '-o', inspector, *flags)
        plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
        for name, options, wrong, expected in [
                ('registered', [], False, 3),
                ('parameter_marker', ['-DPARAMETER_MARKER'], False, 2),
                ('unknown', ['-DMARKER="unknown_native_contract"'], False, 2),
                ('wrong_abi', [], True, 2)]:
            native = work / (name + '-native.o')
            run('clang', '-O1', '-g', '-target', 'bpf', *options,
                '-c', native_source, '-o', native)
            native_bytes = native.read_bytes()
            run('clang', '-O1', '-g', '-emit-llvm', *(['-DWRONG_ABI'] if wrong else []),
                '-c', source, '-o', work / 'source.bc')
            run(inspector, '--erase-annotated-imports', work / 'source.bc', work / 'erased.bc')
            env = {**os.environ, 'EBPFOS_TYPE_BTF': str(native)}
            report = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                work / 'erased.bc', '-o', work / 'typed.bc', env=env).stdout)
            assert report['import_prototypes'] == expected, (name, report)
            second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                work / 'typed.bc', '-o', work / 'twice.bc', env=env).stdout)
            assert second['import_prototypes'] == 0, (name, second)
            for variant in ('erased', 'typed', 'twice'):
                run(inspector, '--check-import-variables', work / (variant + '.bc'))
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    work / (variant + '.bc'), '-o', work / (variant + '.o'))
                for symbol in ('native_import', 'native_const', 'native_tag'):
                    assert tags(work / (variant + '.o'), symbol) == {
                        ('source_function', -1), ('source_parameter', 0)}, (name, variant, symbol)
            before = sections((work / 'erased.o').read_bytes())[1]
            after = sections((work / 'typed.o').read_bytes())[1]
            repeated = sections((work / 'twice.o').read_bytes())[1]
            assert after['.BTF'][1] == repeated['.BTF'][1], name
            assert all(data == after[section][1] for section, (header, data)
                       in before.items() if header[2] & 4), name
            if not wrong and name == 'registered':
                run(inspector, native, work / 'typed.bc', work / 'typed.o', 'imports-only')
            assert native.read_bytes() == native_bytes, name
            print(name, 'PASS', 'import_prototypes=' + str(expected), flush=True)


if __name__ == '__main__':
    main()
