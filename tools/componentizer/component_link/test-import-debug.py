#!/usr/bin/env python3
"""Check unresolved compiled symbols and BTF after linking their bodies."""
import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
__attribute__((noinline))
long outside(long x) { return x + 17; }
__attribute__((section("syscall")))
long root(void *ctx) { return outside((long)ctx); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if result.returncode:
            raise RuntimeError(logs[-1])

    lib = ctypes.CDLL('libbpf.so.1')
    lib.btf__parse.argtypes, lib.btf__parse.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
    lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
    lib.btf__find_by_name_kind.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
    lib.btf__type_by_id.argtypes, lib.btf__type_by_id.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.POINTER(ctypes.c_uint)
    lib.btf__free.argtypes = [ctypes.c_void_p]
    lib.bpf_object__open_file.argtypes, lib.bpf_object__open_file.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
    lib.bpf_object__close.argtypes = [ctypes.c_void_p]
    with tempfile.TemporaryDirectory(prefix='lk-import-debug-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        before = (work / 'source.bc').read_bytes()
        (work / 'members').write_text('root\n')
        (work / 'units.tsv').write_text('function\tunit\nroot\tsource.bc\noutside\tsource.bc\n')
        for mode, inputs in [('module', ['--input', work / 'source.bc']),
                             ('units', ['--units', work / 'units.tsv'])]:
            linked, obj = work / (mode + '.bc'), work / (mode + '.o')
            (work / 'members').write_text('root\n')
            run(args.linker.resolve(), *inputs, '--members', work / 'members', '--entry', 'root',
                '--out', linked, '--graph', args.out / (mode + '-calls.tsv'))
            run('opt', '-passes=verify', linked, '-disable-output')
            run('llvm-dis', linked, '-o', args.out / (mode + '.ll'))
            unresolved = (args.out / (mode + '.ll')).read_text()
            assert 'declare' in unresolved and '@outside' in unresolved
            assert '.ksyms' not in unresolved, 'compiled symbol must not be a native import'
            # Supply the compiled provider before examining the linked form.
            (work / 'members').write_text('root\noutside\n')
            run(args.linker.resolve(), *inputs, '--members', work / 'members', '--entry', 'root',
                '--out', linked, '--graph', args.out / (mode + '-linked-calls.tsv'))
            run('opt', '-passes=verify', linked, '-disable-output')
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', linked, '-o', obj)
            btf = lib.btf__parse(os.fsencode(obj), None)
            assert btf and not lib.libbpf_get_error(btf)
            try:
                ident = lib.btf__find_by_name_kind(btf, b'outside', 12)
                assert ident > 0, 'missing compiled provider FUNC BTF'
                function = lib.btf__type_by_id(btf, ident)
                assert function[1] & 0xffff in (0, 1), 'compiled provider cannot have BTF_FUNC_EXTERN linkage'
                proto = lib.btf__type_by_id(btf, function[2])
                assert (proto[1] >> 24) & 31 == 13 and proto[1] & 0xffff == 1
                for type_id in (proto[2], proto[4]):
                    integer = lib.btf__type_by_id(btf, type_id)
                    assert (integer[1] >> 24) & 31 == 1 and integer[2] == 8
            finally:
                lib.btf__free(btf)
            opened = lib.bpf_object__open_file(os.fsencode(obj), None)
            assert opened and not lib.libbpf_get_error(opened), 'actual object must open'
            lib.bpf_object__close(opened)
        assert (work / 'source.bc').read_bytes() == before
    print('LK_IMPORT_DEBUG_HOST_PASS module and cached-unit unresolved symbols stay ordinary; linked compiled providers preserve defined FUNC BTF and scalar prototype; objects open; KVM unmeasured')


if __name__ == '__main__':
    main()
