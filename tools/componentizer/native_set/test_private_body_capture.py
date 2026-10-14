#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic bulk source capture ABI controls; no native entry executes."""
import argparse
import ctypes as c
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', default='clang-18')
    parser.add_argument('--pahole', type=Path, required=True)
    args = parser.parse_args()
    capture = Path(__file__).with_name('private_body_capture.c')
    with tempfile.TemporaryDirectory() as directory:
        w = Path(directory)
        source = w / 'original.c'
        source.write_text('''
#define __used __attribute__((used))
static long state;
static __attribute__((noinline)) long first(void *unused, long n) { return n + state++; }
static __attribute__((noinline)) long second(void *unused, long n) { return n + state++; }
long caller(long n) { return first(0, n) + second(0, n); }
''')
        listing = w / 'selected.def'
        listing.write_text('NATIVE_FUNCTION(first, first, 0)\nNATIVE_FUNCTION(second, second, 0)\n')
        defines = [f'-DEBPFOS_BODY_SOURCE="{source}"', f'-DEBPFOS_BODY_LIST="{listing}"']
        for optimization in ('-O2', '-Os'):
            for lto in ([], ['-flto']):
                output = w / 'captured.ll'
                subprocess.run([args.clang, optimization, *lto, '-g', '-S', '-emit-llvm',
                                *defines, capture, '-o', output], check=True)
                ir = output.read_text()
                for name in ('first', 'second'):
                    signature = re.search(r'^define.*@' + name + r'\((.*)\).*\{', ir, re.M)
                    assert signature and 'fastcc' not in signature.group(0), ir
                    assert len(signature.group(1).split(',')) == 2, signature.group(0)
                    assert '@ebpfos_native_proto_capture_' + name in ir
                # Both original helpers refer to the same original static object.
                assert len(re.findall(r'^@state =', ir, re.M)) == 1
        subprocess.run([args.clang, '-O2', '-g', '-c', *defines, capture, '-o', w / 'capture.o'], check=True)
        subprocess.run([args.pahole.resolve(), '-J', '-j1',
                        '--btf_features=var,global_var,optimized_func,consistent_func', w / 'capture.o'], check=True)
        lib = c.CDLL('libbpf.so.1')
        lib.btf__parse.argtypes = [c.c_char_p, c.c_void_p]; lib.btf__parse.restype = c.c_void_p
        lib.btf__find_by_name_kind.argtypes = [c.c_void_p, c.c_char_p, c.c_uint]; lib.btf__find_by_name_kind.restype = c.c_int
        lib.btf__type_by_id.argtypes = [c.c_void_p, c.c_uint]; lib.btf__type_by_id.restype = c.POINTER(c.c_uint32)
        lib.btf__free.argtypes = [c.c_void_p]
        btf = lib.btf__parse(str(w / 'capture.o').encode(), None)
        assert btf
        try:
            for name in ('first', 'second'):
                record = lib.btf__find_by_name_kind(btf, ('ebpfos_native_proto_' + name).encode(), 4)
                assert record > 0
                shape = lib.btf__type_by_id(btf, record)
                assert shape[2] == 8 and shape[1] & 65535 == 1
                assert lib.btf__find_by_name_kind(btf, ('ebpfos_native_proto_capture_' + name).encode(), 14) > 0
        finally:
            lib.btf__free(btf)
        subprocess.run([args.clang, '-O2', '-g', '-S', '-emit-llvm',
                        f'-DEBPFOS_BODY_SOURCE="{source}"', '-DEBPFOS_BODY_NAME=first',
                        capture, '-o', w / 'single.ll'], check=True)
        assert '@ebpfos_body_first' in (w / 'single.ll').read_text()
        print('four O2/Os/LTO bulk ABI controls, shared static, source BTF and legacy single mode PASS')


if __name__ == '__main__':
    main()
