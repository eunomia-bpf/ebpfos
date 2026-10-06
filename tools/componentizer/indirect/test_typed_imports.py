#!/usr/bin/env python3
"""Retain native callback BTF types after candidate-only declarations are pruned.

Host compiler regression only; this does not establish verifier admission or
composed execution. Fixtures are C; product passes inspect LLVM IR and BTF.
"""
import argparse
import json
import os
import struct
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/componentizer'))
from test_btf_imports import run
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE = r'''
struct item;
typedef void (*callback)(struct item *);
__attribute__((noinline)) void native_callback(struct item *unused) { asm volatile(""); }
callback published = native_callback;
__attribute__((section("syscall"), used))
int entry(struct item *p, callback target) { target(p); return 3; }
'''
NATIVE = r'''
struct item { unsigned long value; struct item *next; };
#ifdef REGISTERED
__attribute__((btf_decl_tag("bpf_kfunc")))
#endif
#ifdef UNKNOWN_TAG
__attribute__((btf_decl_tag("unknown_native_contract")))
#endif
#ifdef WRONG_ABI
void native_callback(unsigned long p) { asm volatile("" : : "r"(p)); }
#else
void native_callback(struct item *p) { p->value++; }
#endif
'''


def parameter_record(path):
    types = btf_types(path)
    function = next(t for t in types.values()
                    if t['kind'] == 12 and t['name'] == 'native_callback')
    prototype = types[function['target']]
    assert prototype['count'] == 1, prototype
    _, parameter = struct.unpack('<II', prototype['payload'])
    pointer = types[parameter]
    assert pointer['kind'] == 2, pointer
    return types[pointer['target']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--indirect-plugin', type=Path, required=True)
    parser.add_argument('--btf-plugin', type=Path, required=True)
    args = parser.parse_args()
    indirect = '-load-pass-plugin=' + str(args.indirect_plugin.resolve())
    recovery = '-load-pass-plugin=' + str(args.btf_plugin.resolve())
    with tempfile.TemporaryDirectory(prefix='indirect-import-types-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        (work / 'native.c').write_text(NATIVE)
        (work / 'addresses.tsv').write_text('native_callback ffffffff81234567\n')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        discovered = run('opt', indirect, '-passes=ebpfos-indirect-candidates,verify',
                         work / 'source.bc', '-o', work / 'candidates.bc')
        assert discovered.stderr.splitlines() == ['indirect_candidates\tentry\t0\t1\ttype']
        for name, flags, repaired in (
                ('plain', [], True),
                ('registered', ['-DREGISTERED'], True),
                ('registered_unknown', ['-DREGISTERED', '-DUNKNOWN_TAG'], False),
                ('wrong_abi', ['-DREGISTERED', '-DWRONG_ABI'], False)):
            run('clang', '-O1', '-g', '-target', 'bpf', *flags,
                '-c', work / 'native.c', '-o', work / 'native.o')
            native_bytes = (work / 'native.o').read_bytes()
            env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work / 'native.o'),
                   'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv')}
            run('opt', recovery, '-passes=ebpfos-btf-types,verify', work / 'candidates.bc',
                '-o', work / 'pretyped.bc', env=env)
            # The native body is removed. The callback remains in instruction
            # metadata, so dispatch must recreate its declaration from that
            # original (incomplete) source prototype.
            run('opt', '-passes=internalize,globaldce,verify',
                '-internalize-public-api-list=entry', work / 'pretyped.bc',
                '-o', work / 'cut.bc')
            lowered = run('opt', indirect, '-mtriple=bpf',
                          '-passes=ebpfos-indirect-dispatch,verify', work / 'cut.bc',
                          '-o', work / 'dispatch.bc', env=env)
            targets = [line for line in lowered.stderr.splitlines()
                       if line.startswith('indirect_target\t')]
            assert targets == ['indirect_target\tentry\tnative_callback\tnative_import']
            first = json.loads(run('opt', recovery, '-passes=ebpfos-btf-types,verify',
                                   work / 'dispatch.bc', '-o', work / 'typed.bc', env=env).stdout)
            assert first['import_prototypes'] == int(repaired), (name, first)
            second = json.loads(run('opt', recovery, '-passes=ebpfos-btf-types,verify',
                                    work / 'typed.bc', '-o', work / 'twice.bc', env=env).stdout)
            assert second['import_prototypes'] == 0, (name, second)
            for variant in ('dispatch', 'typed', 'twice'):
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    work / (variant + '.bc'), '-o', work / (variant + '.o'))
            before = parameter_record(work / 'dispatch.o')
            after = parameter_record(work / 'typed.o')
            assert before['kind'] == 7 and before['name'] == 'item', (name, before)
            assert after['kind'] == (4 if repaired else 7), (name, after)
            if repaired:
                assert after['target'] == 16 and after['name'] == 'item', after
            control = sections((work / 'dispatch.o').read_bytes())[1]
            typed = sections((work / 'typed.o').read_bytes())[1]
            twice = sections((work / 'twice.o').read_bytes())[1]
            assert all(data == typed[section][1]
                       for section, (header, data) in control.items() if header[2] & 4), name
            assert typed['.BTF'][1] == twice['.BTF'][1], name
            assert (work / 'native.o').read_bytes() == native_bytes, name
            print(name, 'PASS', 'import_prototypes=' + str(first['import_prototypes']), flush=True)


if __name__ == '__main__':
    main()
