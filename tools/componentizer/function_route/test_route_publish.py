#!/usr/bin/env python3
"""Exercise the C++ admission wrapper and its binary BTF (host diagnostics)."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
long observed;
__attribute__((noinline)) long scalar(signed char a, unsigned short b, unsigned long c) {
    observed = a - b + c; return observed;
}
__attribute__((noinline)) void effect(long n) { observed = n; }
__attribute__((noinline)) int *pointer(int *p) { observed = *p; return p; }
struct pair { unsigned long first, second; };
__attribute__((noinline)) unsigned long aggregate(struct pair p, unsigned long n) {
    observed = p.first - p.second + n; return observed;
}
'''
CHECK = r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 1;
    struct bpf_object *object = bpf_object__open_file(argv[1], 0);
    if (libbpf_get_error(object)) return 8;
    int programs = 0;
    struct bpf_program *program;
    bpf_object__for_each_program(program,object) {
        if (strcmp(bpf_program__name(program),"ebpfos_program")) return 9;
        programs++;
    }
    bpf_object__close(object);
    if (programs != 1) return 10;
    struct btf *btf = btf__parse(argv[1], 0);
    if (libbpf_get_error(btf)) return 2;
    int native = btf__find_by_name_kind(btf, "ebpfos_function_entry", BTF_KIND_FUNC);
    int root = btf__find_by_name_kind(btf, "ebpfos_program", BTF_KIND_FUNC);
    if (native < 0 || root < 0) return 3;
    const struct btf_type *np = btf__type_by_id(btf, btf__type_by_id(btf,native)->type);
    const struct btf_type *rp = btf__type_by_id(btf, btf__type_by_id(btf,root)->type);
    if (!btf_is_func_proto(np) || btf_vlen(np) != 3 || btf__resolve_size(btf,np->type) != 8) return 4;
    if (!btf_is_func_proto(rp) || btf_vlen(rp) != 1 || btf__resolve_size(btf,rp->type) != 4) return 5;
    const struct btf_param *param = btf_params(rp);
    if (strcmp(btf__name_by_offset(btf,param->name_off),"ctx")) return 6;
    for (int i=0; i<3; i++) if (!btf_params(np)[i].name_off) return 7;
    btf__free(btf); return 0;
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True, **kwargs)


class PublishTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='route-publish-')
        cls.work = Path(cls.tmp.name)
        cls.plugins = Path(os.environ.get('ROUTE_PLUGIN_DIR', ROOT / '.build/i-indirect'))
        (cls.work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', cls.work / 'source.c', '-o', cls.work / 'source.bc')
        run('clang', '-O1', '-g', '-c', cls.work / 'source.c', '-o', cls.work / 'source.o')
        run('pahole', '-J', cls.work / 'source.o')
        cls.env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(cls.work / 'source.o'),
                   'EBPFOS_ROUTE_NATIVE_ABI': str(cls.work / 'source.bc')}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def emit(self, name):
        env = {**self.env, 'EBPFOS_ROUTE_SYMBOL': name}
        output = self.work / (name + '.bc')
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', self.work / 'source.bc', '-o', output, env=env)
        result = run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_publish.so'),
                     '-passes=ebpfos-route-publish-entry,verify', output, '-o', output, env=env)
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', output, env=env)
        run('clang', '-shared', '-fPIC', output, '-o', output.with_suffix('.so'))
        return ctypes.CDLL(str(output.with_suffix('.so'))), json.loads(result.stdout)[name]

    def test_scalar_result_is_native_long_and_load_root_returns_only_zero(self):
        lib, info = self.emit('scalar')
        entry = lib.ebpfos_function_entry
        entry.argtypes, entry.restype = [ctypes.c_byte, ctypes.c_ushort, ctypes.c_ulong], ctypes.c_long
        root = lib.ebpfos_program
        root.argtypes, root.restype = [ctypes.c_void_p], ctypes.c_int
        for a, b, c in [(-7, 65530, 11), (127, 0, 1 << 40), (-128, 3, 0)]:
            expected = a - b + c
            self.assertEqual(entry(a, b, c), expected)
            frame = (ctypes.c_uint64 * 3)(a, b, c)
            self.assertEqual(root(frame), 0)
            self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, expected)
        self.assertEqual(info['typed_entry'], 'ebpfos_function_entry')
        self.assertEqual(info['entry'], 'ebpfos_program')
        self.assertEqual(info['argument_words'], 3)

    def test_void_and_pointer_results_preserve_actual_types(self):
        lib, _ = self.emit('effect')
        lib.ebpfos_function_entry.argtypes = [ctypes.c_long]
        lib.ebpfos_function_entry.restype = None
        lib.ebpfos_function_entry(1 << 41)
        self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, 1 << 41)
        lib, _ = self.emit('pointer')
        lib.ebpfos_function_entry.argtypes = [ctypes.POINTER(ctypes.c_int)]
        lib.ebpfos_function_entry.restype = ctypes.c_void_p
        value = ctypes.c_int(-123)
        self.assertEqual(lib.ebpfos_function_entry(ctypes.byref(value)), ctypes.addressof(value))
        frame = (ctypes.c_uint64 * 1)(ctypes.addressof(value))
        self.assertEqual(lib.ebpfos_program(frame), 0)
        self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, -123)

    def test_by_value_pair_is_decoded_in_btf_order(self):
        lib, info = self.emit('aggregate')
        frame = (ctypes.c_uint64 * 3)(21, 7, 33)
        self.assertEqual(lib.ebpfos_program(frame), 0)
        self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, 47)
        self.assertEqual(info['argument_words'], 3)

    def test_bpf_elf_keeps_distinct_native_and_admission_btf(self):
        self.emit('scalar')
        output = self.work / 'scalar.bc'
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_function_entry,ebpfos_program,ebpfos_entry_license',
            output, '-o', output)
        obj = self.work / 'program.o'
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', output, '-o', obj)
        (self.work / 'check.c').write_text(CHECK)
        run('clang', '-I', ROOT / 'kernel/tools/lib', self.work / 'check.c',
            '-L', ROOT / '.build/libbpf-syscall-probe/build', '-lbpf',
            '-Wl,-rpath,' + str(ROOT / '.build/libbpf-syscall-probe/build'), '-o', self.work / 'check')
        run(self.work / 'check', obj)


if __name__ == '__main__':
    unittest.main()
