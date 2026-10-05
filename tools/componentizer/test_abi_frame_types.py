#!/usr/bin/env python3
"""Packed arguments retain source pointer types and actual frame offsets in BTF."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/componentizer/whole_kernel'))
from normalize_btf_ext import sections
from native_global_btf import FIXED, VARIABLE

SOURCE = '''
struct node { unsigned long value; struct node *next; };
__attribute__((noinline)) unsigned long wide(unsigned char tag, struct node *n,
    unsigned salt, int bias, unsigned long mask, struct node *next) {
  return (n->value + salt + bias + next->value + tag) ^ mask;
}
unsigned long entry(unsigned long x) {
  struct node n = {x, 0}, next = {x >> 3, &n};
  return wide(x, &n, x >> 7, x >> 13, x << 9, &next);
}
'''
HARNESS = '''
#include <stdio.h>
extern unsigned long entry(unsigned long), native_entry(unsigned long);
int main(void) {
  unsigned long x = 0x49b6e375c12d80afUL;
  for (unsigned i = 0; i < 100000; ++i) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    if (native_entry(x) != entry(x)) return 1;
  }
  puts("packed typed frames: 100000 native differential inputs");
}
'''


def run(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True)


def btf_types(path):
    btf = sections(path.read_bytes())[1]['.BTF'][1]
    _, _, _, header, type_off, type_len, str_off, _ = struct.unpack_from('<HBBIIIII', btf)
    strings, result = btf[header + str_off:], {}
    offset, end, ident = header + type_off, header + type_off + type_len, 1
    while offset < end:
        spelling, info, target = struct.unpack_from('<III', btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        length = FIXED[kind] * (count if kind in VARIABLE else 1)
        result[ident] = dict(name=strings[spelling:strings.index(0, spelling)].decode(),
                             kind=kind, count=count, target=target,
                             payload=btf[offset + 12:offset + 12 + length])
        offset += 12 + length
        ident += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='abi-frame-types-') as directory:
        out = Path(directory)
        plugin = args.plugin.resolve() if args.plugin else out / 'abi.so'
        if not args.plugin:
            flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'passes').stdout.split()
            run('clang++', '-shared', '-fPIC', ROOT / 'tools/componentizer/arena_abi_pass.cpp',
                '-o', plugin, *flags, '-Wl,-z,defs')
        (out / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-S', out / 'source.c', '-o', out / 'source.ll')
        original = (out / 'source.ll').read_text()
        (out / 'native.ll').write_text(original.replace('@entry(', '@native_entry(').replace('@wide(', '@native_wide('))
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-pack-defined-abi,verify',
            '-S', out / 'source.ll', '-o', out / 'packed.ll')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'packed.ll', '-o', out / 'packed.o')
        types = btf_types(out / 'packed.o')
        frame = next(t for t in types.values() if t['name'] == '__ebpfos_args_wide')
        assert frame['kind'] == 4 and frame['target'] == 40 and frame['count'] == 6
        members = [struct.unpack_from('<III', frame['payload'], i * 12) for i in range(6)]
        assert [offset for _, _, offset in members] == [0, 64, 128, 160, 192, 256]
        for index in (1, 5):
            pointer = types[members[index][1]]
            assert pointer['kind'] == 2
            node = types[pointer['target']]
            assert node['kind'] == 4 and node['name'] == 'node'
        wide = next(t for t in types.values() if t['kind'] == 12 and t['name'] == 'wide')
        prototype = types[wide['target']]
        assert prototype['count'] == 1
        _, arg_type = struct.unpack_from('<II', prototype['payload'])
        assert types[arg_type]['kind'] == 2
        assert types[types[arg_type]['target']] == frame
        # Dead-argument elimination retains original DWARF parameter numbers.
        # A discarded pointer preceding the live byte must not shift types.
        (out / 'unused.c').write_text(SOURCE.replace(
            'wide(unsigned char tag', 'wide(const char *unused, unsigned char tag').replace(
            'wide(x,', 'wide(0, x,'))
        run('clang', '-O1', '-g', '-emit-llvm', '-S', out / 'unused.c', '-o', out / 'unused.ll')
        run('opt', '-load-pass-plugin=' + str(plugin), '-internalize-public-api-list=entry',
            '-passes=internalize,deadargelim,ebpfos-pack-defined-abi,verify',
            out / 'unused.ll', '-o', out / 'unused-packed.bc')
        run('llc', '-mtriple=bpf', '-filetype=obj', out / 'unused-packed.bc', '-o', out / 'unused.o')
        optimized_types = btf_types(out / 'unused.o')
        optimized_frame = next(t for t in optimized_types.values() if t['name'] == '__ebpfos_args_wide')
        assert optimized_frame['target'] == 40 and optimized_frame['count'] == 6
        optimized_members = [struct.unpack_from('<III', optimized_frame['payload'], i * 12) for i in range(6)]
        assert [offset for _, _, offset in optimized_members] == [0, 64, 128, 160, 192, 256]
        assert optimized_types[optimized_members[0][1]]['kind'] == 1
        assert optimized_types[optimized_members[1][1]]['kind'] == 2
        # Packing an aggregate result adds a pointer after the actual live
        # parameters, rather than after the original DWARF parameter list.
        pair_source = '''
struct node { unsigned long value; struct node *next; };
struct pair { unsigned long value, status; };
__attribute__((noinline)) struct pair wide(const char *unused, unsigned char tag,
    struct node *n, unsigned salt, int bias, unsigned long mask, struct node *next) {
  return (struct pair){(n->value + salt + bias + next->value + tag) ^ mask, mask};
}
unsigned long entry(unsigned long x) {
  struct node n = {x, 0}, next = {x >> 3, &n};
  struct pair r = wide(0, x, &n, x >> 7, x >> 13, x << 9, &next);
  return r.value + r.status;
}
'''
        (out / 'pair.c').write_text(pair_source)
        run('clang', '-O1', '-g', '-emit-llvm', '-S', out / 'pair.c', '-o', out / 'pair.ll')
        run('opt', '-load-pass-plugin=' + str(plugin), '-internalize-public-api-list=entry',
            '-passes=internalize,deadargelim,ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
            '-S', out / 'pair.ll', '-o', out / 'pair-packed.ll')
        run('llc', '-mtriple=bpf', '-filetype=obj', out / 'pair-packed.ll', '-o', out / 'pair.o')
        pair_types = btf_types(out / 'pair.o')
        pair_frame = next(t for t in pair_types.values() if t['name'] == '__ebpfos_args_wide')
        assert pair_frame['target'] == 48 and pair_frame['count'] == 7
        _, result_pointer, result_offset = struct.unpack_from('<III', pair_frame['payload'], 6 * 12)
        assert result_offset == 320 and pair_types[result_pointer]['kind'] == 2
        assert pair_types[pair_types[result_pointer]['target']]['name'] == 'pair'
        # A source type whose width differs from the lowered value is not a
        # description of that frame field (e.g. ABI coercion or optimization).
        coerced = original.replace('name: "unsigned char", size: 8',
                                   'name: "unsigned char", size: 16')
        assert coerced != original
        (out / 'coerced.ll').write_text(coerced)
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-pack-defined-abi,verify',
            '-S', out / 'coerced.ll', '-o', out / 'coerced-packed.ll')
        run('llc', '-mtriple=bpf', '-filetype=obj', out / 'coerced-packed.ll', '-o', out / 'coerced.o')
        assert not any(t['name'] == '__ebpfos_args_wide' for t in btf_types(out / 'coerced.o').values())
        # Missing debug signatures must not manufacture a frame's pointee type.
        run('opt', '-strip-debug', out / 'source.ll', '-S', '-o', out / 'stripped.ll')
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-pack-defined-abi,verify',
            '-S', out / 'stripped.ll', '-o', out / 'stripped-packed.ll')
        run('llc', '-mtriple=bpf', '-filetype=obj', out / 'stripped-packed.ll', '-o', out / 'stripped.o')
        for name in ('native', 'packed'):
            run('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / (name + '.ll'), '-o', out / (name + '-native.o'))
        (out / 'harness.c').write_text(HARNESS)
        run('clang', out / 'harness.c', out / 'native-native.o', out / 'packed-native.o', '-o', out / 'compare')
        print(run(out / 'compare').stdout.strip())
        (out / 'pair-native.ll').write_text((out / 'pair.ll').read_text().replace(
            '@entry(', '@native_entry(').replace('@wide(', '@native_wide('))
        for name in ('pair-native', 'pair-packed'):
            run('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / (name + '.ll'), '-o', out / (name + '.o'))
        run('clang', out / 'harness.c', out / 'pair-native.o', out / 'pair-packed.o', '-o', out / 'pair-compare')
        print(run(out / 'pair-compare').stdout.strip())
        print('BTF frame offsets and pointer members retained; absent source types remain unspecified; BPF ELF emitted')


if __name__ == '__main__':
    main()
