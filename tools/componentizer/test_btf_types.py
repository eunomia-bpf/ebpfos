#!/usr/bin/env python3
"""Recover matching BTF descriptions without inventing pointer authority."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from test_elf_types import sections
from test_abi_frame_types import btf_types

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r'''
typedef unsigned long word;
struct child { word value; struct child *next; };
struct parent { word marker; struct child child; };
struct flags { unsigned first:3, second:5; struct child *pointer; };
union overlap { struct child *child; struct parent *parent; };
struct child *follow(struct child *p) { return p->next; }
word read_value(struct child *p) { return p->value; }
struct parent *container(struct child *p) { return (void *)((char *)p - __builtin_offsetof(struct parent,child)); }
struct parent *bad_container(struct child *p) { return (void *)((char *)p - 3); }
word bits(struct child *p) { return (word)p + 8; }
struct child *narrow(struct child *p) { return (void *)(word)(unsigned)(word)p; }
struct child *restore(word p) { return (void *)p; }
struct child *same(int choice, struct child *a, struct child *b) { return choice ? a : b; }
void *mixed(int choice, struct child *a, struct parent *b) { return choice ? (void *)a : (void *)b; }
struct child *union_read(union overlap *p) { return p->child; }
struct child *flag_read(struct flags *p) { return p->pointer; }
const struct child *const_follow(const struct child *p) { return p->next; }
struct child *tagged_follow(struct child __attribute__((btf_type_tag("borrowed"))) *p) { return p->next; }
int refused_parameter(struct child *p __attribute__((btf_decl_tag("guarded")))) { return p->value; }
struct marked { struct child *p __attribute__((btf_decl_tag("guarded"))); };
struct child *refused_member(struct marked *p) { return p->p; }
struct rejected_graph;
struct cached_graph { struct rejected_graph *root; };
struct rejected_graph { struct cached_graph cache; struct marked *bad; };
word refused_graph_seed(struct rejected_graph *p) { return (word)p->cache.root; }
word refused_graph_cached(struct cached_graph *p) { return (word)p->root; }
'''
WIDE_SOURCE = r'''
struct child { unsigned long value; struct child *next; };
__attribute__((noinline)) unsigned long wide(unsigned char tag, struct child *p,
    unsigned a, int b, unsigned long c, struct child *q) {
  return tag + p->value + a + b + c + q->value;
}
unsigned long use_wide(struct child *p) { return wide(1,p,2,3,4,p); }
'''


def run(*args, **kwargs):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, **kwargs)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--abi-plugin', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='btf-types-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'source.bc')
        run('clang', '-O1', '-g', '-target', 'bpf', '-c', out / 'source.c', '-o', out / 'source.o')
        assert any(t['kind'] == 18 and t['name'] == 'borrowed' for t in btf_types(out / 'source.o').values())
        run('opt', '-strip-debug', out / 'source.bc', '-o', out / 'stripped.bc')
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(out / 'source.o')}
        report = json.loads(run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify', out / 'stripped.bc', '-o', out / 'typed.bc', env=env).stdout)
        assert report['prototypes'] == 13, report
        assert report['container_relations'] == 1, report
        assert report['integer_pointer_values'] > 0, report
        second = json.loads(run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify', out / 'typed.bc', '-o', out / 'twice.bc', env=env).stdout)
        assert second['prototypes'] == 0 and second['container_relations'] == 1, second
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'irreader', 'bitwriter').stdout.split()
        lib = ROOT / '.build/libbpf-syscall-probe/build'
        run('clang++', ROOT / 'tools/componentizer/test_btf_type_ir.cpp', '-I', ROOT / 'kernel/tools/lib',
            '-L', lib, '-lbpf', '-Wl,-rpath,' + str(lib), '-o', out / 'inspect', *flags)
        run(out / 'inspect', out / 'source.o', out / 'typed.bc')
        for name in ('stripped', 'typed', 'twice'):
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / (name + '.bc'), '-o', out / (name + '.o'))
        control = sections((out / 'stripped.o').read_bytes())[1]
        typed = sections((out / 'typed.o').read_bytes())[1]
        twice = sections((out / 'twice.o').read_bytes())[1]
        assert '.BTF' in typed and '.BTF' not in control
        assert typed['.BTF'][1] == twice['.BTF'][1]
        run(out / 'inspect', out / 'source.o', out / 'typed.bc', out / 'typed.o')
        for name, (header, data) in control.items():
            if header[2] & 4:
                assert data == typed[name][1]
        # Native DWARF/BTF can describe signatures with more than five args,
        # which BPF cannot emit directly. Feed the recovered DI types through
        # the real frame compiler, rather than constructing a test-only frame.
        (out / 'wide.c').write_text(WIDE_SOURCE)
        run('clang', '-O1', '-g', '-c', out / 'wide.c', '-o', out / 'wide-native.o')
        run('pahole', '-J', out / 'wide-native.o')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', out / 'wide.c', '-o', out / 'wide.bc')
        run('opt', '-strip-debug', out / 'wide.bc', '-o', out / 'wide-stripped.bc')
        wide_env = {**os.environ, 'EBPFOS_TYPE_BTF': str(out / 'wide-native.o')}
        run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=ebpfos-btf-types,verify',
            out / 'wide-stripped.bc', '-o', out / 'wide-typed.bc', env=wide_env)
        abi = args.abi_plugin.resolve() if args.abi_plugin else out / 'abi.so'
        if not args.abi_plugin:
            abi_flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'passes').stdout.split()
            run('clang++', '-shared', '-fPIC', ROOT / 'tools/componentizer/arena_abi_pass.cpp',
                '-o', abi, *abi_flags, '-Wl,-z,defs')
        run('opt', '-load-pass-plugin=' + str(abi), '-passes=ebpfos-pack-defined-abi,verify',
            out / 'wide-typed.bc', '-o', out / 'wide-packed.bc')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'wide-packed.bc', '-o', out / 'wide-packed.o')
        types = btf_types(out / 'wide-packed.o')
        frame = next(t for t in types.values() if t['name'] == '__ebpfos_args_wide')
        members = [struct.unpack_from('<III', frame['payload'], i * 12) for i in range(6)]
        assert frame['count'] == 6 and frame['target'] == 40
        assert [offset for _, _, offset in members] == [0, 64, 128, 160, 192, 256]
        for index in (1, 5):
            pointer = types[members[index][1]]
            assert pointer['kind'] == 2 and types[pointer['target']]['name'] == 'child'
        print(json.dumps(report))
        print('BTF prototypes, recursive pointer members, qualifiers, tags and bitfields recovered; source pointer types reach ABI frames; full-width integer descriptions retained; truncations, mixed joins and ambiguous unions skipped; executable bytes unchanged')


if __name__ == '__main__':
    main()
