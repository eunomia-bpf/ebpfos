#!/usr/bin/env python3
"""Execute compiler-produced scalar slot entries (host diagnostics only)."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/componentizer'))
from test_elf_types import sections
SOURCE = r'''
struct ebpfos_component_irq_frame { unsigned long long args[12]; };
struct ebpfos_component_irq_frame keep_frame;
__attribute__((noinline)) int scalar(signed char a, unsigned short b, unsigned long n) {
    return a - b + n;
}
int caller(signed char a, unsigned short b, unsigned long n) { return scalar(a, b, n); }
int (*address_taken)(signed char, unsigned short, unsigned long) = scalar;
long wide_result(unsigned long n) { return n + 1; }
int pointer_argument(int *p) { return *p; }
int cb_integer(int n) { return n - 20; }
void *candidates[] = {(void *)cb_integer};
int after;
int callback_root(unsigned long address, int n) {
    int result = ((int (*)(int))address)(n); after++; return result;
}
'''
MOCK = r'''
#include <stdint.h>
int ebpfos_component_call_slot(void *slot, uint64_t role, const void *context, uint32_t *result) {
    if (!slot) return -11;
    if ((uintptr_t)slot == 1) return -14;
    *result = ((uint32_t (*)(const void *))slot)(context);
    return 0;
}
int fault_count, fault_error;
void bpf_ebpfos_component_fault(int error) { fault_count++; fault_error=error; }
'''
BTF_CHECK = r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 1;
    struct btf *btf = btf__parse(argv[1], 0);
    if (libbpf_get_error(btf)) return 2;
    int id = btf__find_by_name_kind(btf, "ebpfos_function_entry", BTF_KIND_FUNC);
    if (id < 0) return 3;
    const struct btf_type *function = btf__type_by_id(btf, id);
    const struct btf_type *prototype = btf__type_by_id(btf, function->type);
    if (!btf_is_func_proto(prototype) || btf_vlen(prototype) != 1) return 4;
    const struct btf_param *param = btf_params(prototype);
    const char *name = btf__name_by_offset(btf, param->name_off);
    int error = !name || strcmp(name, "arg0");
    btf__free(btf);
    return error ? 5 : 0;
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), capture_output=True, text=True, check=True, **kwargs)


class SlotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='route-slot-')
        cls.work = Path(cls.tmp.name)
        cls.plugins = Path(os.environ.get('ROUTE_PLUGIN_DIR', ROOT / '.build/i-indirect'))
        (cls.work / 'source.c').write_text(SOURCE)
        (cls.work / 'mock.c').write_text(MOCK)
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', cls.work / 'source.c', '-o', cls.work / 'source.bc')
        run('clang', '-O1', '-g', '-c', cls.work / 'source.c', '-o', cls.work / 'source.o')
        run('pahole', '-J', cls.work / 'source.o')
        cls.env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(cls.work / 'source.o'),
                   'EBPFOS_ROUTE_NATIVE_ABI': str(cls.work / 'source.bc')}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def emit(self, name, mode):
        env = {**self.env, 'EBPFOS_ROUTE_SYMBOL': name}
        entry = self.work / (name + '-entry.bc')
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', self.work / 'source.bc', '-o', entry, env=env)
        target = self.work / (name + '-' + mode + '.bc')
        result = run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_slot.so'),
            '-passes=ebpfos-route-slot-' + mode + ',verify', entry, '-o', target, env=env)
        return target, json.loads(result.stdout)[name]

    def test_native_and_program_entries_preserve_values_and_count_fallback(self):
        program, _ = self.emit('scalar', 'program')
        native, info = self.emit('scalar', 'native')
        for path in (program, native):
            run('clang', '-shared', '-fPIC', path, self.work / 'mock.c', '-o', path.with_suffix('.so'))
        provider = ctypes.CDLL(str(program.with_suffix('.so')))
        entry = provider.ebpfos_function_entry
        entry.argtypes, entry.restype = [ctypes.c_void_p], ctypes.c_uint32
        client = ctypes.CDLL(str(native.with_suffix('.so')))
        call = getattr(client, info['native_call'])
        call.argtypes, call.restype = [ctypes.c_byte, ctypes.c_ushort, ctypes.c_ulong], ctypes.c_int
        caller = client.caller
        caller.argtypes, caller.restype = call.argtypes, call.restype
        indirect = ctypes.CFUNCTYPE(ctypes.c_int, *call.argtypes).in_dll(client, 'address_taken')
        slot = ctypes.c_void_p.in_dll(client, info['slot'])
        for bound in (None, ctypes.cast(entry, ctypes.c_void_p).value, 1):
            slot.value = bound
            for a in (-128, -7, 0, 127):
                for b in (0, 65530):
                    for n in (0, 11, 0xffffffff):
                        expected = ctypes.c_int(a - b + n).value
                        self.assertEqual(call(a, b, n), expected)
                        self.assertEqual(caller(a, b, n), expected)
                        self.assertEqual(indirect(a, b, n), expected)
        self.assertEqual(ctypes.c_uint64.in_dll(client, info['compiled']).value, 72)
        self.assertEqual(ctypes.c_uint64.in_dll(client, info['fallback']).value, 144)
        self.assertEqual(info['context_bytes'], 96)

    def test_unsupported_current_slot_abis_fail_explicitly(self):
        for name, error in [('wide_result', 'slot_result_not_u32_or_void'),
                            ('pointer_argument', 'slot_argument_not_scalar')]:
            with self.assertRaises(subprocess.CalledProcessError) as caught:
                self.emit(name, 'program')
            self.assertIn(error, caught.exception.stderr)

    def test_context_entry_propagates_fault_separately_from_scalar_result(self):
        program, _ = self.emit('callback_root', 'program')
        (self.work / 'addresses').write_text('cb_integer 1000\n')
        env = {**self.env, 'EBPFOS_NATIVE_ADDRESSES': str(self.work / 'addresses')}
        dispatch = self.work / 'callback-dispatch.bc'
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'slot-dispatch.so'),
            '-passes=ebpfos-indirect-candidates,ebpfos-indirect-dispatch,verify',
            program, '-o', dispatch, env=env)
        run('clang', '-shared', '-fPIC', dispatch, self.work / 'mock.c', '-o', dispatch.with_suffix('.so'))
        lib = ctypes.CDLL(str(dispatch.with_suffix('.so')))
        entry = lib.ebpfos_function_entry
        entry.argtypes, entry.restype = [ctypes.c_void_p], ctypes.c_uint32
        frame = (ctypes.c_uint64 * 12)(0x1000, 6)
        self.assertEqual(ctypes.c_int(entry(frame)).value, -14)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'fault_count').value, 0)
        frame[0] = 0xbad
        self.assertEqual(entry(frame), 0)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'fault_error').value, -14)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'after').value, 1)

    def test_native_bridge_is_emitted_during_normal_clang_compilation(self):
        (self.work / 'selection').write_text('scalar\n')
        env = {**self.env, 'EBPFOS_ROUTE_COHORT': str(self.work / 'selection'),
               'EBPFOS_ROUTE_EMIT': '1', 'EBPFOS_ROUTE_SLOT_NATIVE': '1'}
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c',
            '-fpass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-fpass-plugin=' + str(self.plugins / 'route_slot.so'),
            self.work / 'source.c', '-o', self.work / 'automatic.bc', env=env)
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', self.work / 'automatic.bc', env=env)
        run('clang', '-shared', '-fPIC', self.work / 'automatic.bc', self.work / 'mock.c', '-o', self.work / 'automatic.so')
        lib = ctypes.CDLL(str(self.work / 'automatic.so'))
        call = lib.caller
        call.argtypes, call.restype = [ctypes.c_byte, ctypes.c_ushort, ctypes.c_ulong], ctypes.c_int
        self.assertEqual(call(-7, 65530, 11), -65526)
        suffix = hashlib.sha256(b'scalar').hexdigest()[:12]
        self.assertEqual(ctypes.c_uint64.in_dll(lib, 'ebpfos_fallback_' + suffix).value, 1)

    def test_compiler_emits_fixed_tuple_oracle_and_probe(self):
        env = {**self.env, 'EBPFOS_ROUTE_SYMBOL': 'scalar', 'EBPFOS_ROUTE_SLOT_ORACLE': '1'}
        target = self.work / 'oracle.bc'
        output = run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
                     '-load-pass-plugin=' + str(self.plugins / 'route_slot.so'),
                     '-passes=ebpfos-route-entry,ebpfos-route-slot-native,verify',
                     self.work / 'source.bc', '-o', target, env=env)
        info = json.loads(output.stdout.splitlines()[-1])['scalar']
        run('clang', '-shared', '-fPIC', target, self.work / 'mock.c', '-o', target.with_suffix('.so'))
        lib = ctypes.CDLL(str(target.with_suffix('.so')))
        probe, oracle = (getattr(lib, info[key]) for key in ('native_probe', 'native_oracle'))
        for call in (probe, oracle):
            call.argtypes, call.restype = [ctypes.c_void_p], ctypes.c_uint32
        frame = (ctypes.c_uint64 * 12)(249, 65530, 11)
        self.assertEqual(probe(frame), ctypes.c_uint32(-65526).value)
        self.assertEqual(probe(frame), oracle(frame))
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 2)

    def test_actual_bpf_object_has_named_btf_context_parameter(self):
        program, _ = self.emit('scalar', 'program')
        reduced = self.work / 'bpf-program.bc'
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_function_entry',
            program, '-o', reduced)
        obj = self.work / 'bpf-program.o'
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', reduced, '-o', obj)
        self.assertEqual(sections(obj.read_bytes())[1]['license'][1], b'GPL\0')
        (self.work / 'btf-check.c').write_text(BTF_CHECK)
        library = ROOT / '.build/libbpf-syscall-probe/build'
        run('clang', '-I', ROOT / 'kernel/tools/lib', self.work / 'btf-check.c',
            '-L', library, '-lbpf', '-Wl,-rpath,' + str(library), '-o', self.work / 'btf-check')
        run(self.work / 'btf-check', obj)


if __name__ == '__main__':
    unittest.main()
