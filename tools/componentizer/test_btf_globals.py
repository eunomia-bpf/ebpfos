#!/usr/bin/env python3
"""Check actual emitted native VAR types after pointer-global type erasure."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from test_abi_frame_types import btf_types
from test_elf_types import sections

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r'''
#ifdef DEEP_DECL_TAG
struct hidden { unsigned long marked __attribute__((btf_decl_tag("guarded"))); };
#endif
struct child { unsigned long value; struct child *next;
#ifdef DEEP_DECL_TAG
struct hidden *deep;
#endif
};
#ifdef NATIVE_BTF
struct child *native_pointer;
const struct child *native_const;
struct child __attribute__((btf_type_tag("borrowed"))) *native_tag;
struct child *wrong_abi;
#else
#ifdef LOST_TYPES
extern void *native_pointer __attribute__((section(".ksyms"), btf_decl_tag("source_global")));
extern void *native_const __attribute__((section(".ksyms")));
extern void *native_tag __attribute__((section(".ksyms")));
#else
extern struct child *native_pointer __attribute__((section(".ksyms"), btf_decl_tag("source_global")));
extern const struct child *native_const __attribute__((section(".ksyms")));
extern struct child __attribute__((btf_type_tag("borrowed"))) *native_tag __attribute__((section(".ksyms")));
#endif
extern unsigned long wrong_abi __attribute__((section(".ksyms")));
#endif
struct child *component_storage;
unsigned long read_pointer(void) { return ((struct child *)native_pointer)->next->value; }
unsigned long read_const(void) { return ((const struct child *)native_const)->value; }
unsigned long read_tag(void) { return ((struct child *)native_tag)->value; }
unsigned long read_wrong(void) { return (unsigned long)wrong_abi; }
struct child *read_storage(void) { return component_storage; }
#ifdef DEEP_DECL_TAG
unsigned long read_deep(void) { return ((struct child *)native_pointer)->deep->marked; }
#endif
'''


def run(*args, **kwargs):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, **kwargs)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--control-plugin', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='btf-globals-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-target', 'bpf', '-DNATIVE_BTF', '-c',
            out / 'source.c', '-o', out / 'native.o')
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs',
                    'core', 'irreader', 'bitwriter').stdout.split()
        lib = ROOT / '.build/libbpf-syscall-probe/build'
        run('clang++', ROOT / 'tools/componentizer/test_btf_type_ir.cpp',
            '-I', ROOT / 'kernel/tools/lib', '-L', lib, '-lbpf', '-Wl,-rpath,' + str(lib),
            '-o', out / 'inspect', *flags)
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(out / 'native.o')}
        plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
        reports = []
        for lost in (False, True):
            run('clang', '-O1', '-g', '-emit-llvm', '-c', *(['-DLOST_TYPES'] if lost else []),
                out / 'source.c', '-o', out / 'frontend.bc')
            # Clang omits standalone extern-variable DI. Reproduce the
            # section lowerer's precise/void* fallback through LLVM APIs.
            run(out / 'inspect', '--describe-global-types', out / 'frontend.bc',
                out / 'source.bc', 'lost' if lost else 'precise')
            first = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'source.bc', '-o', out / 'typed.bc', env=env).stdout)
            assert first['global_import_types'] == (3 if lost else 0), first
            second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'typed.bc', '-o', out / 'twice.bc', env=env).stdout)
            assert second['global_import_types'] == 0, second
            for name in ('source', 'typed', 'twice'):
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    out / (name + '.bc'), '-o', out / (name + '.o'))
            original = sections((out / 'source.o').read_bytes())[1]
            typed = sections((out / 'typed.o').read_bytes())[1]
            twice = sections((out / 'twice.o').read_bytes())[1]
            assert typed['.BTF'][1] == twice['.BTF'][1]
            assert all(data == typed[name][1] for name, (header, data) in original.items() if header[2] & 4)
            run(out / 'inspect', out / 'native.o', out / 'typed.bc', out / 'typed.o', 'globals-only')
            if lost and args.control_plugin:
                run('opt', '-load-pass-plugin=' + str(args.control_plugin.resolve()),
                    '-passes=ebpfos-btf-types,verify', out / 'source.bc', '-o', out / 'control.bc', env=env)
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'control.bc', '-o', out / 'control.o')
                rejected = subprocess.run([str(out / 'inspect'), str(out / 'native.o'), str(out / 'control.bc'),
                    str(out / 'control.o'), 'globals-only'], capture_output=True, text=True)
                assert rejected.returncode == 1 and 'global type differs from native VAR' in rejected.stderr, rejected
                print('control emitted type failure:', rejected.stderr.strip())
            types = btf_types(out / 'typed.o')
            assert any(t['kind'] == 17 and t['name'] == 'source_global' for t in types.values())
            wrong = next(t for t in types.values() if t['kind'] == 14 and t['name'] == 'wrong_abi')
            assert types[wrong['target']]['kind'] != 2
            reports.append(first)
        run(out / 'inspect', '--erase-global-types', out / 'source.bc', out / 'missing.bc')
        missing = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'missing.bc', '-o', out / 'missing-typed.bc', env=env).stdout)
        assert missing['global_import_types'] == 3, missing
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            out / 'missing-typed.bc', '-o', out / 'missing-typed.o')
        run(out / 'inspect', out / 'native.o', out / 'missing-typed.bc', out / 'missing-typed.o', 'globals-only')
        run(out / 'inspect', '--duplicate-var', out / 'native.o', out / 'ambiguous.btf')
        ambiguous = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'source.bc', '-o', out / 'ambiguous.bc',
            env={**env, 'EBPFOS_TYPE_BTF': str(out / 'ambiguous.btf')}).stdout)
        assert ambiguous['global_import_types'] == 2, ambiguous
        # An unrelated nested member annotation blocks full graph import.
        # The existing declaration importer retains the complete outer
        # record and stops at stored pointers, never dropping a member tag
        # from a complete imported nested record.
        run('clang', '-O1', '-g', '-target', 'bpf', '-DNATIVE_BTF', '-DDEEP_DECL_TAG',
            '-c', out / 'source.c', '-o', out / 'deep-native.o')
        run('clang', '-O1', '-g', '-emit-llvm', '-DLOST_TYPES', '-DDEEP_DECL_TAG',
            '-c', out / 'source.c', '-o', out / 'deep-frontend.bc')
        run(out / 'inspect', '--describe-global-types', out / 'deep-frontend.bc', out / 'deep.bc', 'lost')
        deep_env = {**env, 'EBPFOS_TYPE_BTF': str(out / 'deep-native.o')}
        deep = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'deep.bc', '-o', out / 'deep-typed.bc', env=deep_env).stdout)
        assert deep['global_import_types'] == 3, deep
        second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
            out / 'deep-typed.bc', '-o', out / 'deep-twice.bc', env=deep_env).stdout)
        assert second['global_import_types'] == 0, second
        for name in ('deep', 'deep-typed', 'deep-twice'):
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / (name + '.bc'), '-o', out / (name + '.o'))
        run(out / 'inspect', out / 'deep-native.o', out / 'deep-typed.bc', out / 'deep-typed.o', 'globals-partial')
        types = btf_types(out / 'deep-typed.o')
        assert any(t['kind'] == 7 and t['name'] == 'hidden' for t in types.values())
        original = sections((out / 'deep.o').read_bytes())[1]
        typed = sections((out / 'deep-typed.o').read_bytes())[1]
        twice = sections((out / 'deep-twice.o').read_bytes())[1]
        assert typed['.BTF'][1] == twice['.BTF'][1]
        assert all(data == typed[name][1] for name, (header, data) in original.items() if header[2] & 4)
        print(json.dumps({'pointer_globals': reports, 'missing': missing, 'ambiguous': ambiguous, 'nested': deep}))


if __name__ == '__main__':
    main()
