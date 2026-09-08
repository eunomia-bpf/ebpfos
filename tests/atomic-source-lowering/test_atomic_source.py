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
        self.assertEqual(count, 5)  # the aligned base also proves p+8 alignment

    def test_sibling_field_alignment(self):
        prefix = 'target datalayout = "e-p:64:64-i64:64"\ndeclare void @source_add(ptr, i64, ptr)\n'
        for offset, expected in [('120', 1), ('124', 0), ('%index', 0)]:
            source = prefix + f"""define void @update(ptr %p, i64 %index) {{
entry:
  %field = getelementptr i8, ptr %p, i64 {offset}
  store i32 0, ptr %field, align 8
  call void @source_add(ptr %p, i64 1, ptr %p)
  ret void
}}
"""
            with self.subTest(offset=offset):
                count, ir = self.lower(source)
                self.assertEqual(count, expected)
                if expected:
                    self.assertIn('atomicrmw volatile add ptr %p, i64 1 seq_cst, align 8', ir)
        source = prefix + """define void @update(ptr %p, ptr %other, i1 %condition) {
entry:
  br i1 %condition, label %aligned, label %merge
aligned:
  %field = getelementptr i8, ptr %p, i64 120
  store i32 0, ptr %field, align 8
  br label %merge
merge:
  %unrelated = getelementptr i8, ptr %other, i64 120
  store i32 0, ptr %unrelated, align 8
  call void @source_add(ptr %p, i64 1, ptr %p)
  ret void
}
"""
        self.assertEqual(self.lower(source)[0], 0)

    def test_nested_siblings_and_access_order(self):
        source = """target datalayout = "e-p:64:64-i64:64"
declare void @source_add(ptr, i64, ptr)
define void @update(ptr %p) {
entry:
  %target = getelementptr i8, ptr %p, i64 8
  %outer = getelementptr i8, ptr %p, i64 112
  %field = getelementptr i8, ptr %outer, i64 8
  store i32 0, ptr %field, align 8
  call void @source_add(ptr %target, i64 1, ptr %target)
  ret void
}
"""
        self.assertEqual(self.lower(source)[0], 1)
        later = source.replace('  store i32 0, ptr %field, align 8\n', '').replace(
            '  ret void', '  store i32 0, ptr %field, align 8\n  ret void')
        self.assertEqual(self.lower(later)[0], 0)
        self.assertEqual(self.lower(source.replace('i64 112', 'i64 -112'))[0], 0)

    def test_alignment_dominates_across_diamond_and_loop(self):
        prefix = ('target datalayout = "e-p:64:64-i64:64"\n'
                  'declare void @source_add(ptr, i64, ptr)\n'
                  'define void @update(ptr %p, i1 %condition) {\n')
        access = '  %field = getelementptr i8, ptr %p, i64 8\n  store i32 0, ptr %field, align 8\n'
        diamond = ('entry:\n' + access + '  br i1 %condition, label %left, label %right\n'
                   'left:\n  br label %merge\nright:\n  br label %merge\nmerge:\n'
                   '  call void @source_add(ptr %p, i64 1, ptr %p)\n  ret void\n}\n')
        count, ir = self.lower(prefix + diamond)
        self.assertEqual(count, 1)
        self.assertIn('atomicrmw volatile add', ir)
        # Exercise both real control-flow paths and preserve the original access.
        lib = self.out / 'diamond.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(self.out / 'output.ll'), '-o', str(lib)], check=True, capture_output=True)
        update = ctypes.CDLL(str(lib)).update
        update.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_bool]
        update.restype = None
        for condition in (False, True):
            values = (ctypes.c_uint64 * 2)(7, 9)
            update(values, condition)
            self.assertEqual(list(values), [8, 0])
        loop = ('entry:\n' + access + '  br label %loop\nloop:\n'
                '  call void @source_add(ptr %p, i64 1, ptr %p)\n'
                '  br i1 %condition, label %loop, label %done\ndone:\n  ret void\n}\n')
        self.assertEqual(self.lower(prefix + loop)[0], 1)
        # A dead predecessor cannot supply evidence, or erase valid dominance.
        dead = 'dead:\n  %other = load volatile i64, ptr %p, align 8\n  br label %merge\n'
        self.assertEqual(self.lower(prefix + diamond.replace('merge:\n', dead + 'merge:\n'))[0], 1)
        self.assertEqual(self.lower(prefix + diamond.replace(access, '').replace('merge:\n', dead + 'merge:\n'))[0], 0)
        # A store only on one arm, or only after the first loop iteration, does not dominate.
        partial = diamond.replace(access, '').replace('left:\n', 'left:\n' + access)
        self.assertEqual(self.lower(prefix + partial)[0], 0)
        wrapped = diamond.replace('  %field = getelementptr i8, ptr %p, i64 8',
            '  %far = getelementptr i8, ptr %p, i64 9223372036854775807\n'
            '  %farther = getelementptr i8, ptr %far, i64 9223372036854775807\n'
            '  %field = getelementptr i8, ptr %farther, i64 10')
        self.assertEqual(self.lower(prefix + wrapped)[0], 0)
        latch = loop.replace(access, '').replace('  br i1 %condition, label %loop', access + '  br i1 %condition, label %loop')
        self.assertEqual(self.lower(prefix + latch)[0], 0)
        unreachable = ('entry:\n  ret void\ndead:\n' + access +
                       '  call void @source_add(ptr %p, i64 1, ptr %p)\n  ret void\n}\n')
        self.assertEqual(self.lower(prefix + unreachable)[0], 0)

    def test_32bit_reference_flags_and_wrapping(self):
        modes = ['add32', 'sub32', 'subzero32', 'addnegative32']
        source = 'target datalayout = "e-p:64:64-i64:64"\n'
        for mode in modes:
            result = 'void' if mode in ['add32', 'sub32'] else 'i8'
            call = '' if result == 'void' else '%flag = '
            ret = 'ret void' if result == 'void' else 'ret i8 %flag'
            source += f"""declare {result} @source_{mode}(ptr, i32, ptr)
define {result} @{mode}(ptr align 4 %p, i32 %amount) {{
  {call}call {result} @source_{mode}(ptr %p, i32 %amount, ptr %p)
  {ret}
}}
"""
        providers = [provider('source_' + mode, mode) for mode in modes]
        count, ir = self.lower(source, providers)
        self.assertEqual(count, 4)
        self.assertNotIn(' nsw ', ir)
        self.assertIn('icmp slt i32', ir)
        lib = self.out / 'reference32.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(self.out / 'output.ll'), '-o', str(lib)], check=True, capture_output=True)
        operations = ctypes.CDLL(str(lib))
        for mode in modes:
            operation = getattr(operations, mode)
            operation.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32]
            operation.restype = None if mode in ['add32', 'sub32'] else ctypes.c_uint8
            for before, amount in [(0, 1), (1, 1), (0x7fffffff, 1), (0xffffffff, 1), (0, 0xffffffff), (0x80000000, 0x80000000)]:
                with self.subTest(mode=mode, before=before, amount=amount):
                    after = (before - amount if mode.startswith('sub') else before + amount) & 0xffffffff
                    value = ctypes.c_uint32(before)
                    flag = operation(ctypes.byref(value), amount)
                    self.assertEqual(value.value, after)
                    if mode == 'subzero32': self.assertEqual(flag, int(after == 0))
                    if mode == 'addnegative32': self.assertEqual(flag, int(bool(after & 0x80000000)))
        self.assertEqual(self.lower(source.replace('ptr align 4 %p', 'ptr %p'), providers)[0], 0)
        wrong_flag = provider('source_addnegative32', 'addnegative32')
        descriptor = wrong_flag['semantic_descriptor']
        descriptor['constraints'] = descriptor['constraints'].replace('@ccs', '@cco')
        descriptor['constraints_sha256'] = 'sha256:' + hashlib.sha256(descriptor['constraints'].encode()).hexdigest()
        self.assertEqual(self.lower(source, providers[:-1] + [wrong_flag])[0], 3)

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
