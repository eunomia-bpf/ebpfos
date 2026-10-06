#!/usr/bin/env python3
"""Execute compiler-produced typed bindings against a host L1 service mock."""
import ctypes
import json
import os
import shlex
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
#include <setjmp.h>
struct ebpfos_component_call { struct ebpfos_component_call *previous; int fault; };
struct ebpfos_component_call *active;
int repeat, enter_count, exit_count, fault_mode;
int ebpfos_component_typed_enter(void *slot, uint64_t role, uint32_t id,
                                 struct ebpfos_component_call *call, void **entry) {
    enter_count++;
    if (!slot) return -2;
    if (id != 7) return -71;
    call->previous = active; call->fault = 0; active = call; *entry = slot; return 0;
}
int ebpfos_component_typed_exit(struct ebpfos_component_call *call) {
    exit_count++;
    if (!call->fault && repeat > 0) { repeat--; return 1; }
    active = call->previous; return call->fault;
}
void bpf_ebpfos_component_fault(int error) { if (active) active->fault = error; }
__attribute__((noinline)) long wide(long n) { return n - 20; }
long caller(long n) { return wide(n); }
long (*address_taken)(long) = wide;
long compiled_wide(long n) { if (fault_mode) bpf_ebpfos_component_fault(-14); return n - 20; }
long observed;
__attribute__((noinline)) void effect(long n) { observed = n; }
void compiled_effect(long n) { observed = n; }
__attribute__((noinline)) int *pointer(int *p__nullable) { return p__nullable; }
int *compiled_pointer(int *p) { return p; }
__attribute__((noinline)) long logical_caller(int *p) {
    return (p ? *p : 0) + (__builtin_return_address(0) != 0);
}
long compiled_logical_caller(int *p) { return (p ? *p : 0) + 1; }
__attribute__((noinline)) void four_pointers(void *a, void *b, void *c, void *d) {
    observed = (uintptr_t)a + (uintptr_t)b + (uintptr_t)c + (uintptr_t)d;
}
struct pair { unsigned long first, second; };
__attribute__((noinline)) struct pair aggregate(struct pair p) {
    p.first++; p.second--; return p;
}
struct pair compiled_aggregate(struct pair p) { p.first++; p.second--; return p; }
__attribute__((noinline)) long aggregate_pointer(struct pair pair, int *p__nullable) {
    return pair.first + pair.second + (p__nullable ? *p__nullable : 0);
}
long compiled_aggregate_pointer(struct pair pair, int *p) {
    return pair.first + pair.second + (p ? *p : 0);
}
struct packed_pair { char first; unsigned long second; } __attribute__((packed));
__attribute__((noinline)) long packed_pointer(struct packed_pair pair, int *p__nullable) {
    return pair.first + pair.second + (p__nullable ? *p__nullable : 0);
}
long compiled_packed_pointer(struct packed_pair pair, int *p) {
    return pair.first + pair.second + (p ? *p : 0);
}
struct pointer_wrapper { int *value; };
__attribute__((noinline)) long wrapper_pointer(struct pointer_wrapper wrapper, int *p__nullable) {
    return (wrapper.value != 0) + (p__nullable ? *p__nullable : 0);
}
long compiled_wrapper_pointer(struct pointer_wrapper wrapper, int *p) {
    return (wrapper.value != 0) + (p ? *p : 0);
}
long exercise_aggregate_pointer(void) { return aggregate_pointer((struct pair){41, 2}, 0); }
long exercise_packed_pointer(void) { return packed_pointer((struct packed_pair){1, 42}, 0); }
long exercise_wrapper_pointer(void) { return wrapper_pointer((struct pointer_wrapper){0}, 0); }
static jmp_buf escape;
int step_count;
__attribute__((noreturn,noinline)) void endless(void) {
    for (;;) observed++;
}
void compiled_endless(void) {
    if (++step_count == 3) longjmp(escape, 1);
}
int exercise_endless(void) {
    if (!setjmp(escape)) endless();
    active = 0; /* The test escape bypasses the final physical exit. */
    return step_count;
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True, **kwargs)


class BindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='route-binding-')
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
        output = self.work / (name + '-' + self._testMethodName + '.bc')
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', self.work / 'source.bc', '-o', output, env=env)
        result = run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_binding.so'),
                     '-passes=ebpfos-route-native-binding,verify', output, '-o', output, env=env)
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', output, env=env)
        run('clang', '-shared', '-fPIC', output, '-o', output.with_suffix('.so'))
        lib = ctypes.CDLL(str(output.with_suffix('.so')))
        info = json.loads(result.stdout)[name]
        ctypes.c_uint32.in_dll(lib, info['native_btf_id']).value = 7
        return lib, info

    def bind(self, lib, info, callback):
        ctypes.c_void_p.in_dll(lib, info['slot']).value = ctypes.cast(getattr(lib, callback), ctypes.c_void_p).value

    def test_early_parameter_metadata_ignores_inlined_callee_variables(self):
        source = Path(__file__).with_name('test_route_debug.cpp')
        flags = shlex.split(run('llvm-config', '--cxxflags', '--ldflags',
                                '--system-libs', '--libs', 'core').stdout)
        binary = self.work / 'parameter-contract'
        run('clang++', source, *flags, '-std=c++17', '-o', binary)
        result = subprocess.run([str(binary)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_native_and_entry_btf_retain_parameter_contract(self):
        _, info = self.emit('pointer')
        output = self.work / ('pointer-' + self._testMethodName + '.bc')
        obj = output.with_suffix('.so')
        run('pahole', '-J', obj)
        check = self.work / 'parameter-btf.c'
        check.write_text(r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 4) return 1;
    struct btf *btf = btf__parse(argv[1], 0);
    if (libbpf_get_error(btf)) return 2;
    for (int i = 2; i < argc; ++i) {
        int id = btf__find_by_name_kind(btf, argv[i], BTF_KIND_FUNC);
        if (id < 0) return 3;
        const struct btf_type *fn = btf__type_by_id(btf, id);
        const struct btf_type *proto = btf__type_by_id(btf, fn->type);
        if (!btf_is_func_proto(proto) || btf_vlen(proto) != 1) return 4;
        if (strcmp(btf__name_by_offset(btf, btf_params(proto)[0].name_off),
                   "p__nullable")) return 5;
    }
    btf__free(btf);
    return 0;
}
''')
        library = ROOT / '.build/libbpf-syscall-probe/build'
        run('clang', '-I', ROOT / 'kernel/tools/lib', check, '-L', library,
            '-lbpf', '-Wl,-rpath,' + str(library), '-o', check.with_suffix(''))
        run(check.with_suffix(''), obj, 'ebpfos_function_entry', 'pointer')

    def test_wide_values_direct_and_address_taken_calls_and_reentry(self):
        lib, info = self.emit('wide')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [ctypes.c_long], ctypes.c_long
        lib.caller.argtypes, lib.caller.restype = call.argtypes, call.restype
        indirect = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_long).in_dll(lib, 'address_taken')
        for bound in (False, True):
            if bound:
                self.bind(lib, info, 'compiled_wide')
            for n in (6, -1, 1 << 42):
                for fn in (call, lib.caller, indirect):
                    self.assertEqual(fn(n), n - 20)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 9)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 9)
        ctypes.c_int.in_dll(lib, 'repeat').value = 2
        before = ctypes.c_int.in_dll(lib, 'exit_count').value
        self.assertEqual(call(77), 57)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'exit_count').value - before, 3)
        self.assertEqual(ctypes.c_void_p.in_dll(lib, 'active').value, None)

    def test_legitimate_negative_result_is_distinct_from_fault_status(self):
        lib, info = self.emit('wide')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [ctypes.c_long], ctypes.c_long
        self.bind(lib, info, 'compiled_wide')
        self.assertEqual(call(6), -14)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 1)
        ctypes.c_int.in_dll(lib, 'fault_mode').value = 1
        self.assertEqual(call(6), -14)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 1)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 1)
        self.assertEqual(ctypes.c_void_p.in_dll(lib, 'active').value, None)
        ctypes.c_uint32.in_dll(lib, info['native_btf_id']).value = 9
        self.assertEqual(call(6), -14)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 2)

    def test_noreturn_source_allows_physical_steps_to_return(self):
        lib, info = self.emit('endless')
        self.bind(lib, info, 'compiled_endless')
        ctypes.c_int.in_dll(lib, 'repeat').value = 2
        self.assertEqual(lib.exercise_endless(), 3)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'enter_count').value, 1)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'exit_count').value, 2)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 0)

    def test_void_pointer_and_aggregate_results_use_actual_native_abi(self):
        lib, info = self.emit('effect')
        self.bind(lib, info, 'compiled_effect')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [ctypes.c_long], None
        call(1 << 41)
        self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, 1 << 41)
        lib, info = self.emit('pointer')
        self.bind(lib, info, 'compiled_pointer')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [ctypes.POINTER(ctypes.c_int)], ctypes.c_void_p
        value = ctypes.c_int(43)
        self.assertEqual(call(ctypes.byref(value)), ctypes.addressof(value))
        before = ctypes.c_int.in_dll(lib, 'enter_count').value
        self.assertEqual(call(None), None)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'enter_count').value, before)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 1)
        class Pair(ctypes.Structure):
            _fields_ = [('first', ctypes.c_ulong), ('second', ctypes.c_ulong)]
        lib, info = self.emit('aggregate')
        self.bind(lib, info, 'compiled_aggregate')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [Pair], Pair
        result = call(Pair(1 << 40, 99))
        self.assertEqual((result.first, result.second), ((1 << 40) + 1, 98))

    def test_nullable_contract_comes_from_live_export_not_native_prototype(self):
        # A mock exercises emitted branch/bitmap behavior; KVM separately
        # checks stock global BTF, nullable/non-null rebind and entry counts.
        runtime = self.work / 'nullable-runtime.c'
        runtime.write_text(SOURCE + r"""
int null_allowed = 1;
int ebpfos_component_typed_enter_args(void *slot, uint64_t role, uint32_t id,
    struct ebpfos_component_call *call, void **entry, uint64_t null_args) {
    if (null_args && !null_allowed) return -22;
    return ebpfos_component_typed_enter(slot, role, id, call, entry);
}
""")
        run('clang', '-O1', '-g', '-c', runtime, '-o', runtime.with_suffix('.o'))
        run('pahole', '-J', runtime.with_suffix('.o'))
        # The module must also supply the API body for the host diagnostic.
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', runtime,
            '-o', self.work / 'nullable-source.bc')
        saved = self.env.copy()
        source = self.work / 'source.bc'
        original = source.read_bytes()
        try:
            source.write_bytes((self.work / 'nullable-source.bc').read_bytes())
            self.env = {**self.env, 'EBPFOS_ROUTE_RUNTIME_BTF': str(runtime.with_suffix('.o'))}
            lib, info = self.emit('pointer')
        finally:
            source.write_bytes(original)
            self.env = saved
        self.assertEqual(info['null_contract'], 'published-export')
        self.bind(lib, info, 'compiled_pointer')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [ctypes.POINTER(ctypes.c_int)], ctypes.c_void_p
        self.assertEqual(call(None), None)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 1)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 0)
        # The same native prototype must not authorize NULL after a rebind
        # to an export whose checked argument contract requires non-null.
        ctypes.c_int.in_dll(lib, 'null_allowed').value = 0
        self.assertEqual(call(None), None)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 1)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 1)
        value = ctypes.c_int(43)
        self.assertEqual(call(ctypes.byref(value)), ctypes.addressof(value))
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 2)

    def test_null_mask_uses_native_parameters_after_aggregate_lowering(self):
        runtime = self.work / 'aggregate-null-runtime.c'
        runtime.write_text(SOURCE + r'''
uint64_t observed_null_args;
int ebpfos_component_typed_enter_args(void *slot, uint64_t role, uint32_t id,
    struct ebpfos_component_call *call, void **entry, uint64_t null_args) {
    observed_null_args = null_args;
    if (null_args & ~UINT64_C(2)) return -22;
    return ebpfos_component_typed_enter(slot, role, id, call, entry);
}
''')
        run('clang', '-O1', '-g', '-c', runtime, '-o', runtime.with_suffix('.o'))
        run('pahole', '-J', runtime.with_suffix('.o'))
        source = self.work / 'source.bc'
        original, saved = source.read_bytes(), self.env
        try:
            run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', runtime, '-o', source)
            self.env = {**self.env, 'EBPFOS_ROUTE_BTF': str(runtime.with_suffix('.o')),
                        'EBPFOS_ROUTE_RUNTIME_BTF': str(runtime.with_suffix('.o'))}
            for name, expected in (('aggregate_pointer', 43),
                                   ('packed_pointer', 43), ('wrapper_pointer', 0)):
                with self.subTest(name=name):
                    lib, info = self.emit(name)
                    self.bind(lib, info, 'compiled_' + name)
                    call = getattr(lib, 'exercise_' + name)
                    call.argtypes, call.restype = [], ctypes.c_long
                    if name == 'wrapper_pointer':
                        class Wrapper(ctypes.Structure):
                            _fields_ = [('value', ctypes.POINTER(ctypes.c_int))]
                        # The frontend folds the all-constant wrapper caller.
                        call = getattr(lib, info['native_call'])
                        call.argtypes = [Wrapper, ctypes.POINTER(ctypes.c_int)]
                        call.restype = ctypes.c_long
                        actual = call(Wrapper(None), None)
                    else:
                        actual = call()
                    self.assertEqual(actual, expected)
                    self.assertEqual(ctypes.c_uint64.in_dll(lib, 'observed_null_args').value, 2)
                    self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 1)
                    self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 0)
        finally:
            source.write_bytes(original)
            self.env = saved

    def test_nullable_caller_service_preserves_seventh_word_argument(self):
        runtime = self.work / 'caller-runtime.c'
        runtime.write_text(SOURCE + r'''
uint64_t observed_null_args, observed_caller;
int ebpfos_component_typed_enter_caller(void *slot, uint64_t role, uint32_t id,
    struct ebpfos_component_call *call, void **entry, unsigned long caller) {
    observed_caller = caller;
    return ebpfos_component_typed_enter(slot, role, id, call, entry);
}
int ebpfos_component_typed_enter_args(void *slot, uint64_t role, uint32_t id,
    struct ebpfos_component_call *call, void **entry, uint64_t null_args) {
    observed_null_args = null_args;
    return ebpfos_component_typed_enter(slot, role, id, call, entry);
}
int ebpfos_component_typed_enter_caller_args(void *slot, uint64_t role, uint32_t id,
    struct ebpfos_component_call *call, void **entry, uint64_t null_args,
    unsigned long caller) {
    observed_caller = caller;
    return ebpfos_component_typed_enter_args(slot, role, id, call, entry, null_args);
}
''')
        run('clang', '-O1', '-g', '-c', runtime, '-o', runtime.with_suffix('.o'))
        run('pahole', '-J', runtime.with_suffix('.o'))
        source = self.work / 'source.bc'
        original, saved = source.read_bytes(), self.env
        try:
            run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', runtime, '-o', source)
            self.env = {**saved, 'EBPFOS_ROUTE_RUNTIME_BTF': str(runtime.with_suffix('.o'))}
            lib, info = self.emit('logical_caller')
        finally:
            source.write_bytes(original)
            self.env = saved
        self.assertEqual(info['null_contract'], 'published-export')
        self.bind(lib, info, 'compiled_logical_caller')
        call = getattr(lib, info['native_call'])
        call.argtypes, call.restype = [ctypes.POINTER(ctypes.c_int)], ctypes.c_long
        self.assertEqual(call(None), 1)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, 'observed_null_args').value, 1)
        self.assertNotEqual(ctypes.c_uint64.in_dll(lib, 'observed_caller').value, 0)
        value = ctypes.c_int(43)
        self.assertEqual(call(ctypes.byref(value)), 44)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, 'observed_null_args').value, 0)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['compiled']).value, 2)
        self.assertEqual(ctypes.c_uint64.in_dll(lib, info['fallback']).value, 0)
        self.assertIsNone(ctypes.c_void_p.in_dll(lib, 'active').value)

    def test_native_binding_emits_in_normal_clang_pipeline(self):
        (self.work / 'cohort').write_text('wide\n')
        env = {**self.env, 'EBPFOS_ROUTE_COHORT': str(self.work / 'cohort'),
               'EBPFOS_ROUTE_EMIT': '1', 'EBPFOS_ROUTE_TYPED_NATIVE': '1',
               'EBPFOS_ROUTE_TYPED_ORACLE': '1'}
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c',
            '-fpass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-fpass-plugin=' + str(self.plugins / 'route_binding.so'),
            self.work / 'source.c', '-o', self.work / 'automatic.bc', env=env)
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', self.work / 'automatic.bc', env=env)
        run('clang', '-shared', '-fPIC', self.work / 'automatic.bc', '-o', self.work / 'automatic.so')
        lib = ctypes.CDLL(str(self.work / 'automatic.so'))
        lib.caller.argtypes, lib.caller.restype = [ctypes.c_long], ctypes.c_long
        self.assertEqual(lib.caller(1 << 40), (1 << 40) - 20)
        _, info = self.emit('wide')
        self.assertNotIn('native_oracle', info)
        # Only the diagnostic build above requested an oracle alias.
        oracle = getattr(lib, info['native_call'].replace('native_call', 'native_oracle'))
        oracle.argtypes, oracle.restype = [ctypes.c_long], ctypes.c_long
        self.assertEqual(oracle(1 << 40), (1 << 40) - 20)

    def test_native_binding_preserves_kernel_target_options(self):
        (self.work / 'kernel-cohort').write_text('four_pointers\n')
        env = {**self.env, 'EBPFOS_ROUTE_COHORT': str(self.work / 'kernel-cohort'),
               'EBPFOS_ROUTE_EMIT': '1', 'EBPFOS_ROUTE_TYPED_NATIVE': '1'}
        ir = self.work / 'kernel-target.bc'
        run('clang', '-O2', '-g', '-mno-sse', '-mno-sse2', '-mno-red-zone',
            '-fpass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-fpass-plugin=' + str(self.plugins / 'route_binding.so'),
            '-emit-llvm', '-c', self.work / 'source.c', '-o', ir, env=env)
        obj = ir.with_suffix('.o')
        run('llc', '-filetype=obj', ir, '-o', obj)
        instructions = run('llvm-objdump', '-d', obj).stdout
        # This shape previously vectorized the four NULL checks using xmm
        # registers and faulted at early boot before kernel FPU setup.
        self.assertNotIn('%xmm', instructions)
        self.assertNotIn('%ymm', instructions)
        self.assertNotIn('%zmm', instructions)

    def test_runtime_layout_uses_separate_btf_without_changing_source_role(self):
        # A bootstrap runtime has additional types and different source IDs.
        # Its BTF supplies only the lease storage and service prototypes.
        runtime = self.work / 'runtime.c'
        runtime.write_text('struct extra { long words[37]; }; struct extra keep;\n' + SOURCE)
        run('clang', '-O1', '-g', '-c', runtime, '-o', runtime.with_suffix('.o'))
        run('pahole', '-J', runtime.with_suffix('.o'))
        _, original = self.emit('wide')
        saved = self.env.copy()
        try:
            self.env['EBPFOS_ROUTE_RUNTIME_BTF'] = str(runtime.with_suffix('.o'))
            _, bootstrap = self.emit('wide')
        finally:
            self.env = saved
        self.assertEqual(bootstrap['role'], original['role'])
        self.assertEqual(bootstrap['scope_bytes'], original['scope_bytes'])


if __name__ == '__main__':
    unittest.main()
