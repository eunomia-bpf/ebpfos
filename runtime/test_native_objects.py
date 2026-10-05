#!/usr/bin/env python3
"""Native global binding preserves live identity, PHIs and field accesses."""
import ctypes
import json
from pathlib import Path
import subprocess
import tempfile

from generate_native_objects import generate

IR = '''target triple = "x86_64-unknown-linux-gnu"
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
%struct.object = type { i64, i64 }
@live = global %struct.object zeroinitializer
@private = internal global %struct.object zeroinitializer
define i64 @read_live(ptr %other, i1 %choose) {
 br i1 %choose, label %a, label %b
a:
 br label %join
b:
 br label %join
join:
 %object = phi ptr [@live, %a], [%other, %b]
 %field = getelementptr %struct.object, ptr %object, i32 0, i32 1
 %value = load i64, ptr %field
 ret i64 %value
}
define ptr @identity() { ret ptr @live }
define i64 @constant_gep() {
 %value = load i64, ptr getelementptr (%struct.object, ptr @live, i32 0, i32 1)
 ret i64 %value
}
define ptr @private_identity() { ret ptr @private }
'''


def main():
    with tempfile.TemporaryDirectory(prefix='r-native-object-') as temp:
        work = Path(temp)
        plugin = work / 'pass.so'
        source = Path(__file__).resolve().parents[1] / 'tools/componentizer/function_route/native_objects.cpp'
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags',
                                         '--libs', 'core', 'passes'], text=True).split()
        subprocess.run(['clang++', '-shared', '-fPIC', str(source), '-o', str(plugin),
                        *flags, '-Wl,-z,defs'], check=True)
        (work / 'input.ll').write_text(IR)
        result = subprocess.check_output(['opt', '-load-pass-plugin=' + str(plugin),
            '-passes=ebpfos-route-native-objects,verify', str(work / 'input.ll'),
            '-o', str(work / 'bound.bc')], text=True)
        bindings = json.loads(result)
        assert bindings == [{'symbol': 'live', 'kind': 'struct', 'type': 'object',
                             'size': 16, 'helper': 'bpf_ebpfos_function_global_live'}]
        types = {1: ['STRUCT', 'object', 'size=16 vlen=2', []]}
        kernel, bpf = generate(bindings, types, {'live': 'B'})
        assert 'return &live;' in kernel and 'const struct object *' in bpf
        # Duplicate native BTF IDs do not require a fabricated numeric ID.
        generate(bindings, {**types, 2: types[1]}, {'live': 'B'})
        for wrong_types, wrong_symbols in ((types, {'live': 'b'}),
                ({1: ['STRUCT', 'object', 'size=8 vlen=1', []]}, {'live': 'B'}),
                ({}, {'live': 'B'})):
            try:
                generate(bindings, wrong_types, wrong_symbols)
            except ValueError:
                pass
            else:
                raise AssertionError('bad native binding accepted')
        # Host diagnostic: link to a live C object with a different initializer,
        # mutate it between calls, and compare against another object's fields.
        (work / 'binding.c').write_text('''
struct object { unsigned long a, b; } live = {9, 123};
const struct object *bpf_ebpfos_function_global_live(void) { return &live; }
const struct object *ebpfos_native_ref_live(void) { return bpf_ebpfos_function_global_live(); }
''')
        subprocess.run(['llc', '-mtriple=x86_64-unknown-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', str(work / 'bound.bc'),
            '-o', str(work / 'bound.o')], check=True)
        subprocess.run(['clang', '-shared', '-fPIC', str(work / 'bound.o'),
            str(work / 'binding.c'), '-o', str(work / 'test.so')], check=True)
        lib = ctypes.CDLL(str(work / 'test.so'))
        obj = ctypes.c_uint64 * 2
        live = obj.in_dll(lib, 'live')
        other = obj(4, 567)
        lib.read_live.argtypes = [ctypes.c_void_p, ctypes.c_bool]
        lib.read_live.restype = ctypes.c_uint64
        lib.constant_gep.restype = ctypes.c_uint64
        lib.identity.restype = ctypes.c_void_p
        for value in (0, 1, 123, 1 << 63, (1 << 64) - 1):
            live[1] = value
            assert lib.identity() == ctypes.addressof(live)
            assert lib.read_live(other, True) == value
            assert lib.read_live(other, False) == other[1]
            assert lib.constant_gep() == value
        (work / 'relocation.ll').write_text(IR + '\n@holder = global ptr @live\n')
        unsupported = subprocess.run(['opt', '-load-pass-plugin=' + str(plugin),
            '-passes=ebpfos-route-native-objects,verify', '-disable-output',
            str(work / 'relocation.ll')], capture_output=True, text=True)
        assert unsupported.returncode and 'initializer relocation unsupported' in unsupported.stderr
        print('PASS: live object identity/fields, PHI/GEP lowering, invalid bindings rejected')


if __name__ == '__main__':
    main()
