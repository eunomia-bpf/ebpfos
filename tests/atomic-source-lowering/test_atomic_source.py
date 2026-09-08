import ctypes
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('atomic_source', ROOT / 'tools/component-gen/atomic_source_lowering.py')
atomic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atomic)
ALIASES = {'source_add': 'add64', 'source_subzero': 'subzero64', 'source_xadd': 'xadd32', 'source_cmpxchg': 'cmpxchg64'}


def provider(symbol, mode):
    operation, constraints, signature, bits = atomic.CONTRACTS[mode]
    template = atomic.PREFIX + operation
    args = [{'type': 'ptr', 'llvm_prefix': f'ptr elementtype(i{bits})', 'value_kind': 'dynamic'},
            {'type': f'i{bits}'},
            {'type': 'ptr', 'llvm_prefix': f'ptr elementtype(i{bits})', 'value_kind': 'dynamic'}]
    if mode == 'cmpxchg64':
        args.append({'type': 'i64'})
    return {'symbol': symbol, 'provider_kind': 'verified-koperation-leaf', 'semantic_descriptor': {
        'abi': 'direct', 'qualifiers': 'sideeffect', 'template': template, 'constraints': constraints,
        'signature': signature, 'arguments': args,
        **{key + '_sha256': 'sha256:' + hashlib.sha256(value.encode()).hexdigest()
           for key, value in [('template', template), ('constraints', constraints)]}}}


class AtomicSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.transform = cls.out / 'transform'
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++', '-std=c++17', '-I', str(ROOT / 'tools/component-gen'),
                        str(Path(__file__).with_name('transform.cpp')), *flags,
                        '-l:libLLVM.so.18.1', '-o', str(cls.transform)], check=True)
        cls.source = Path(__file__).with_name('operation.ll').read_text()
        cls.providers = [provider(symbol, mode) for symbol, mode in ALIASES.items()]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def lower(self, source, providers=None):
        src, dst = self.out / 'input.ll', self.out / 'output.ll'
        src.write_text(atomic.annotate_accesses(source, self.providers if providers is None else providers))
        count = int(subprocess.check_output([str(self.transform), str(src), str(dst)], text=True))
        subprocess.run(['opt', '-passes=verify', '-disable-output', str(dst)], check=True)
        return count, dst.read_text()

    def test_executed_atomic_flags_and_updates(self):
        count, ir = self.lower(self.source)
        self.assertEqual(count, 5)
        self.assertEqual(ir.count('seq_cst'), 7)  # two orderings on each compare exchange
        self.assertEqual(ir.count('atomicrmw volatile'), 3)
        self.assertEqual(ir.count('cmpxchg volatile'), 2)
        lib = self.out / 'operation.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(self.out / 'output.ll'), '-o', str(lib)], check=True, capture_output=True)
        operation = ctypes.CDLL(str(lib)).operation
        operation.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
        operation.restype = ctypes.c_uint64
        values = (ctypes.c_uint64 * 2)(7, 4)
        self.assertEqual(operation(values), 1)
        self.assertEqual(list(values), [9, 7])

    def test_subtraction_zero_flag_and_wrapping(self):
        source = self.source + '\ndefine i8 @zero_case(ptr align 8 %p) {\n  %flag = call i8 @source_subzero(ptr %p, i64 2, ptr %p)\n  ret i8 %flag\n}\n'
        count, _ = self.lower(source)
        self.assertEqual(count, 6)
        lib = self.out / 'zero.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(self.out / 'output.ll'), '-o', str(lib)], check=True, capture_output=True)
        operation = ctypes.CDLL(str(lib)).zero_case
        operation.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
        operation.restype = ctypes.c_uint8
        for before, after, flag in [(2, 0, 1), (0, (1 << 64) - 2, 0)]:
            value = ctypes.c_uint64(before)
            self.assertEqual(operation(ctypes.byref(value)), flag)
            self.assertEqual(value.value, after)

    def test_only_fully_discharged_providers_leave_closure(self):
        _, ir = self.lower(self.source)
        self.assertEqual(atomic.fully_lowered_providers(ir, self.providers), set(ALIASES))
        source = self.source.replace('  %zero = call',
            '  call void @source_add(ptr %p, i64 1, ptr null)\n  %zero = call')
        _, ir = self.lower(source)
        self.assertEqual(atomic.fully_lowered_providers(ir, self.providers),
                         set(ALIASES) - {'source_add'})
        with self.assertRaisesRegex(ValueError, 'reserved'):
            atomic.annotate_accesses(ir, self.providers)

    def test_unproved_alignment_keeps_source_calls(self):
        count, _ = self.lower(self.source.replace('ptr align 8 %p', 'ptr %p'))
        self.assertEqual(count, 0)

    def test_dominating_aligned_access_is_evidence(self):
        source = self.source.replace('ptr align 8 %p', 'ptr %p').replace('entry:', 'entry:\n  %aligned = load volatile i64, ptr %p, align 8')
        count, _ = self.lower(source)
        self.assertEqual(count, 4)  # derived p+8 conservatively remains opaque

    def test_different_memory_operands_rejected(self):
        source = self.source.replace('call void @source_add(ptr %p, i64 1, ptr %p)', 'call void @source_add(ptr %p, i64 1, ptr null)')
        count, _ = self.lower(source)
        self.assertEqual(count, 4)

    def test_unauthenticated_descriptor_rejected(self):
        providers = [provider(symbol, mode) for symbol, mode in ALIASES.items()]
        providers[0]['semantic_descriptor']['constraints_sha256'] = 'sha256:bad'
        count, _ = self.lower(self.source, providers)
        self.assertEqual(count, 4)

    def test_sret_wrong_layout_rejected(self):
        source = self.source.replace('{ i8, i64 }', '{ i8, i32 }').replace('%old = load i64', '%old = load i32').replace('%failedold = load i64', '%failedold = load i32').replace('icmp eq i64 %old', 'icmp eq i32 %old').replace('icmp eq i64 %failedold', 'icmp eq i32 %failedold')
        count, _ = self.lower(source)
        self.assertEqual(count, 3)

    def test_packed_sret_rejected(self):
        count, _ = self.lower(self.source.replace('{ i8, i64 }', '<{ i8, i64 }>'))
        self.assertEqual(count, 3)

    def test_datalayout_sret_offset_rejected(self):
        count, _ = self.lower(self.source.replace('i64:64', 'i64:32'))
        self.assertEqual(count, 3)

    def test_mismatched_call_signature_rejected(self):
        source = self.source.replace('declare void @source_add(ptr, i64, ptr)', 'declare void @source_add(ptr, i32, ptr)')
        count, _ = self.lower(source)
        self.assertEqual(count, 4)


if __name__ == '__main__':
    unittest.main()
