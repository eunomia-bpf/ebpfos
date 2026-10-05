#!/usr/bin/env python3
"""Exercise compiler-emitted entries against real native definitions (host diagnostic)."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = r'''
#include <stdint.h>
struct pair { uint64_t lo, hi; };
struct item { int count; long payload; };
int narrow(signed char a, unsigned short b) { return a - b; }
_Bool boolean(_Bool a) { return !a; }
struct pair pair_result(uint64_t a, uint64_t b) { return (struct pair){a + 1, b + 2}; }
struct item *identity(struct item *p) { return p; }
long write_field(struct item *p, int count) { p->count = count; return p->payload; }
long wide(long a,long b,long c,long d,long e,long f,long g) { return a+b+c+d+e+f+g; }
void void_result(struct item *p) { p->payload++; }
'''

def run(*args, **kwargs):
    proc = subprocess.run(list(map(str, args)), capture_output=True, text=True, **kwargs)
    if proc.returncode: raise RuntimeError(proc.stderr)
    return proc


class Pair(ctypes.Structure):
    _fields_ = [('lo', ctypes.c_uint64), ('hi', ctypes.c_uint64)]


class Item(ctypes.Structure):
    _fields_ = [('count', ctypes.c_int), ('payload', ctypes.c_long)]


class EntryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='route-entry-')
        cls.work = Path(cls.tmp.name)
        cls.plugin = Path(os.environ.get('ROUTE_ENTRY_PLUGIN', ROOT / '.build/i-indirect/route_entry.so'))
        (cls.work / 'source.c').write_text(FIXTURE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', cls.work / 'source.c', '-o', cls.work / 'source.bc')
        run('clang', '-O1', '-g', '-c', cls.work / 'source.c', '-o', cls.work / 'source.o')
        run('pahole', '-J', cls.work / 'source.o')
        cls.names = ['narrow', 'boolean', 'pair_result', 'identity', 'write_field', 'wide', 'void_result']
        (cls.work / 'names').write_text('\n'.join(cls.names))
        cls.env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(cls.work / 'source.o'),
                   'EBPFOS_ROUTE_COHORT': str(cls.work / 'names'),
                   'EBPFOS_ROUTE_NATIVE_ABI': str(cls.work / 'source.bc')}
        native_plugin = cls.plugin.with_name('route_native_abi.so')
        cls.env['EBPFOS_ROUTE_NATIVE_DECLARATIONS'] = str(cls.work / 'native.c')
        run('opt', '-load-pass-plugin=' + str(native_plugin), '-passes=ebpfos-route-native-abi',
            '-disable-output', cls.work / 'source.bc', env=cls.env)
        run('clang', '-O2', '-g', '-emit-llvm', '-c', cls.work / 'native.c', '-o', cls.work / 'native.bc')
        cls.env['EBPFOS_ROUTE_NATIVE_ABI'] = str(cls.work / 'native.bc')
        output = run('opt', '-load-pass-plugin=' + str(cls.plugin), '-passes=ebpfos-route-entry,verify',
                     cls.work / 'source.bc', '-o', cls.work / 'entry.bc', env=cls.env)
        cls.report = json.loads(output.stdout)
        run('clang', '-shared', '-fPIC', cls.work / 'entry.bc', '-o', cls.work / 'entry.so')
        cls.lib = ctypes.CDLL(str(cls.work / 'entry.so'))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def call(self, symbol, result, args, values):
        row = self.report[symbol]
        self.assertNotIn('error', row)
        self.assertEqual(row['entry_calling_convention'], 0)
        direct, entry = getattr(self.lib, symbol), getattr(self.lib, row['entry'])
        for fn in (direct, entry):
            fn.restype, fn.argtypes = result, args
        return direct(*values), entry(*values)

    def test_integer_extension_and_bool(self):
        self.assertEqual(self.call('narrow', ctypes.c_int, [ctypes.c_byte, ctypes.c_ushort], [-7, 65530]), (-65537, -65537))
        self.assertEqual(self.call('boolean', ctypes.c_bool, [ctypes.c_bool], [True]), (False, False))

    def test_pair_result_and_wide_native_abi(self):
        a, b = self.call('pair_result', Pair, [ctypes.c_uint64, ctypes.c_uint64], [11, 22])
        self.assertEqual((a.lo, a.hi), (b.lo, b.hi))
        self.assertEqual(self.call('wide', ctypes.c_long, [ctypes.c_long] * 7, range(1, 8)), (28, 28))

    def test_pointer_identity_and_direct_write(self):
        item = Item(4, 123)
        value = ctypes.pointer(item)
        a, b = self.call('identity', ctypes.POINTER(Item), [ctypes.POINTER(Item)], [value])
        self.assertEqual(ctypes.addressof(a.contents), ctypes.addressof(b.contents))
        entry = getattr(self.lib, self.report['write_field']['entry'])
        entry.restype, entry.argtypes = ctypes.c_long, [ctypes.POINTER(Item), ctypes.c_int]
        self.assertEqual(entry(value, 91), 123)
        self.assertEqual(item.count, 91)
        entry = getattr(self.lib, self.report['void_result']['entry'])
        entry.restype, entry.argtypes = None, [ctypes.POINTER(Item)]
        entry(value)
        self.assertEqual(item.payload, 124)

    def test_metadata_and_no_frame_helpers(self):
        ir = run('llvm-dis', self.work / 'entry.bc', '-o', '-').stdout
        self.assertIn('!ebpfos.route.entries', ir)
        self.assertNotIn('ebpfos_function_arg_', ir)
        self.assertNotIn('ebpfos_function_writeback_', ir)
        for name in self.names:
            self.assertEqual(self.report[name]['entry'], 'ebpfos_entry_' + hashlib.sha256(name.encode()).hexdigest()[:12])

    def test_lto_changed_prototype_has_no_publishable_entry(self):
        # Simulate an IPO optimization of a source parameter's representation.
        # It remains a valid LLVM module but no longer has the native BTF ABI.
        ir = run('llvm-dis', self.work / 'source.bc', '-o', '-').stdout
        ir = ir.replace('@boolean(i1', '@boolean(i8', 1)
        ir = ir.replace('xor i1 %0, true', 'trunc i8 %0 to i1', 1)
        ir = ir.replace('metadata i1 %0', 'metadata i8 %0')
        (self.work / 'changed.ll').write_text(ir)
        env = {**self.env, 'EBPFOS_ROUTE_SYMBOL': 'boolean'}
        env.pop('EBPFOS_ROUTE_COHORT')
        report = json.loads(run('opt', '-load-pass-plugin=' + str(self.plugin),
            '-passes=ebpfos-route-entry,verify', '-disable-output', self.work / 'changed.ll', env=env).stdout)
        self.assertEqual(report['boolean'], {'error': 'native_parameter_type'})

    def test_clang_pipeline_emits_before_ipo(self):
        env = {**self.env, 'EBPFOS_ROUTE_EMIT': '1'}
        report = json.loads(run('clang', '-O1', '-g', '-emit-llvm', '-c',
            '-fpass-plugin=' + str(self.plugin), self.work / 'source.c',
            '-o', self.work / 'automatic.bc', env=env).stdout)
        self.assertEqual(set(report), set(self.names))
        self.assertTrue(all('entry' in row for row in report.values()))
        run('opt', '-passes=verify', '-disable-output', self.work / 'automatic.bc')

    @unittest.skipUnless(os.environ.get('ROUTE_ABI_PLUGIN'), 'set ROUTE_ABI_PLUGIN for ABI integration')
    def test_internal_packing_preserves_native_entries(self):
        env = {**self.env}
        run('opt', '-load-pass-plugin=' + str(self.plugin),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', self.work / 'entry.bc', env=env)
        run('opt', '-load-pass-plugin=' + os.environ['ROUTE_ABI_PLUGIN'],
            '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
            self.work / 'entry.bc', '-o', self.work / 'packed.bc')
        run('opt', '-load-pass-plugin=' + str(self.plugin),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', self.work / 'packed.bc', env=env)
        run('clang', '-shared', '-fPIC', self.work / 'packed.bc', '-o', self.work / 'packed.so')
        lib = ctypes.CDLL(str(self.work / 'packed.so'))
        pair = getattr(lib, self.report['pair_result']['entry'])
        pair.restype, pair.argtypes = Pair, [ctypes.c_uint64, ctypes.c_uint64]
        result = pair(11, 22)
        self.assertEqual((result.lo, result.hi), (12, 24))
        wide = getattr(lib, self.report['wide']['entry'])
        wide.restype, wide.argtypes = ctypes.c_long, [ctypes.c_long] * 7
        self.assertEqual(wide(*range(1, 8)), 28)

    @unittest.skipUnless(os.environ.get('ROUTE_ABI_CONTROL_PLUGIN'), 'set ROUTE_ABI_CONTROL_PLUGIN for old packing regression')
    def test_changed_entry_abi_is_rejected(self):
        run('opt', '-load-pass-plugin=' + os.environ['ROUTE_ABI_CONTROL_PLUGIN'],
            '-passes=ebpfos-pack-defined-return,verify', self.work / 'entry.bc', '-o', self.work / 'bad-packed.bc')
        proc = subprocess.run(['opt', '-load-pass-plugin=' + str(self.plugin),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', str(self.work / 'bad-packed.bc')],
            env=self.env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('native entry ABI changed during lowering: pair_result', proc.stderr)

    @unittest.skipUnless(os.environ.get('ROUTE_ABI_PLUGIN'), 'set ROUTE_ABI_PLUGIN for ABI integration')
    def test_allocator_argument_indexes_survive_private_packing(self):
        source = self.work / 'allocator.c'
        source.write_text('''
#include <stdlib.h>
__attribute__((noinline, alloc_size(1)))
void *allocate(unsigned long n, long a, long b, long c, long d, long e) {
    return malloc(n + 0 * (a + b + c + d + e));
}
void *allocation_root(unsigned long n) { return allocate(n, 1, 2, 3, 4, 5); }
''')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', self.work / 'allocator.bc')
        run('opt', '-load-pass-plugin=' + os.environ['ROUTE_ABI_PLUGIN'],
            '-passes=ebpfos-pack-defined-abi,verify', self.work / 'allocator.bc',
            '-o', self.work / 'allocator-packed.bc')
        run('clang', '-shared', '-fPIC', self.work / 'allocator-packed.bc', '-o', self.work / 'allocator.so')
        lib = ctypes.CDLL(str(self.work / 'allocator.so'))
        lib.allocation_root.argtypes, lib.allocation_root.restype = [ctypes.c_ulong], ctypes.c_void_p
        memory = lib.allocation_root(32)
        self.assertTrue(memory)
        ctypes.memset(memory, 0xa5, 32)
        libc = ctypes.CDLL(None)
        libc.free.argtypes = [ctypes.c_void_p]
        libc.free(memory)

    @unittest.skipUnless(os.environ.get('ROUTE_DISPATCH_PLUGIN'), 'set ROUTE_DISPATCH_PLUGIN for dispatch integration')
    def test_typed_result_and_fault_boundaries(self):
        source = self.work / 'callbacks.c'
        source.write_text("""
struct item { int count; long payload; };
struct item *cb_ptr(struct item *p) { return p; }
void cb_void(struct item *p) { p->count++; }
int cb_integer(struct item *p) { return -14; }
void *candidates[] = {(void *)cb_ptr, (void *)cb_void, (void *)cb_integer};
int after;
struct item *pointer_root(struct item *(*callback)(struct item *), struct item *p) {
    struct item *value = callback(p); after++; return value;
}
void void_root(void (*callback)(struct item *), struct item *p) { callback(p); after++; }
int integer_root(int (*callback)(struct item *), struct item *p) {
    int value = callback(p); after++; return value;
}
""")
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', source, '-o', self.work / 'callbacks.bc')
        run('clang', '-O1', '-g', '-c', source, '-o', self.work / 'callbacks.o')
        run('pahole', '-J', self.work / 'callbacks.o')
        (self.work / 'callback-names').write_text('pointer_root\nvoid_root\ninteger_root\n')
        env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(self.work / 'callbacks.o'),
               'EBPFOS_ROUTE_COHORT': str(self.work / 'callback-names'),
               'EBPFOS_ROUTE_NATIVE_DECLARATIONS': str(self.work / 'callback-native.c')}
        run('opt', '-load-pass-plugin=' + str(self.plugin.with_name('route_native_abi.so')),
            '-passes=ebpfos-route-native-abi', '-disable-output', self.work / 'callbacks.bc', env=env)
        run('clang', '-O2', '-emit-llvm', '-c', self.work / 'callback-native.c', '-o', self.work / 'callback-native.bc')
        env['EBPFOS_ROUTE_NATIVE_ABI'] = str(self.work / 'callback-native.bc')
        entries = json.loads(run('opt', '-load-pass-plugin=' + str(self.plugin),
            '-passes=ebpfos-route-entry,verify', self.work / 'callbacks.bc', '-o', self.work / 'callbacks-entry.bc', env=env).stdout)
        (self.work / 'addresses').write_text('cb_ptr 1000\ncb_void 2000\ncb_integer 3000\n')
        env['EBPFOS_NATIVE_ADDRESSES'] = str(self.work / 'addresses')
        run('opt', '-load-pass-plugin=' + os.environ['ROUTE_DISPATCH_PLUGIN'],
            '-passes=ebpfos-indirect-candidates,ebpfos-indirect-dispatch,verify',
            self.work / 'callbacks-entry.bc', '-o', self.work / 'callbacks-dispatch.bc', env=env)
        (self.work / 'fault.c').write_text('int faults, fault_error; void bpf_ebpfos_component_fault(int error) { faults++; fault_error=error; }')
        run('clang', '-shared', '-fPIC', self.work / 'callbacks-dispatch.bc', self.work / 'fault.c', '-o', self.work / 'callbacks.so')
        lib = ctypes.CDLL(str(self.work / 'callbacks.so'))
        pointer = getattr(lib, entries['pointer_root']['entry'])
        pointer.argtypes, pointer.restype = [ctypes.c_void_p, ctypes.POINTER(Item)], ctypes.POINTER(Item)
        void = getattr(lib, entries['void_root']['entry'])
        void.argtypes, void.restype = [ctypes.c_void_p, ctypes.POINTER(Item)], None
        integer = getattr(lib, entries['integer_root']['entry'])
        integer.argtypes, integer.restype = [ctypes.c_void_p, ctypes.POINTER(Item)], ctypes.c_int
        item = Item(9, 12)
        result = pointer(0x1000, ctypes.pointer(item))
        self.assertEqual(ctypes.addressof(result.contents), ctypes.addressof(item))
        void(0x2000, ctypes.pointer(item))
        self.assertEqual(item.count, 10)
        self.assertEqual(integer(0x3000, ctypes.pointer(item)), -14)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'faults').value, 0)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'after').value, 3)
        self.assertFalse(pointer(0xbad, ctypes.pointer(item)))
        void(0xbad, ctypes.pointer(item))
        self.assertEqual(integer(0xbad, ctypes.pointer(item)), 0)
        self.assertEqual(item.count, 10)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'after').value, 3)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'faults').value, 3)
        self.assertEqual(ctypes.c_int.in_dll(lib, 'fault_error').value, -14)

    def test_repeated_emission_rejects_namespace_collision(self):
        proc = subprocess.run(['opt', '-load-pass-plugin=' + str(self.plugin),
            '-passes=ebpfos-route-entry,verify', str(self.work / 'entry.bc'), '-disable-output'],
            env=self.env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('route entry name already exists', proc.stderr)


if __name__ == '__main__':
    unittest.main()
