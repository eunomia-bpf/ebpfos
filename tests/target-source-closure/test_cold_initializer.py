"""Execute LLVM recipe extraction and reject unsupported constructor effects."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import cold_initializer
import target_component_providers


class ColdInitializerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.path = pathlib.Path(cls.temporary.name)
        cls.binary = cls.path / "extract"
        cold_initializer.compile_analyzer(cls.binary)
        cls.reference = cls.path / "reference.ll"
        cls.fill = target_component_providers.memory_provider("arbitrary_fill_identity", "llvm.memset.p0.i64")
        cls.reference.write_text(cls.fill)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def extract(self, body, extra="", size=64, declaration="ptr %p", ok=True):
        ir = self.path / "input.ll"
        ir.write_text('target datalayout = "e-p:64:64"\n' + extra +
                      '\ndefine void @ctor(' + declaration + ') {\n' + body + '\n}\n')
        result = subprocess.run([str(self.binary), str(ir), str(self.reference), "ctor", str(size)],
                                capture_output=True, text=True)
        if not ok:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("cold initializer:", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)[0]

    def test_nested_calls_constant_and_self_writes_preserve_other_bytes(self):
        recipe = self.extract('''
  %field = getelementptr { i64, [2 x ptr], i32 }, ptr %p, i64 0, i32 1
  call void @helper(ptr %field)
  %counter = getelementptr { i64, [2 x ptr], i32 }, ptr %p, i64 0, i32 2
  store i32 33, ptr %counter, align 4
  store i64 -1, ptr %p, align 8
  ret void''', '''
define void @helper(ptr %head) {
  store volatile ptr %head, ptr %head, align 8
  %next = getelementptr ptr, ptr %head, i64 1
  store ptr %head, ptr %next, align 8
  ret void
}''')
        image = bytearray([0xa5] * 96)
        cold_initializer.apply(image, 16, 0x1000, recipe)
        expected = bytearray([0xa5] * 96)
        expected[16:24] = b'\xff' * 8
        expected[24:40] = (0x1008).to_bytes(8, 'little') * 2
        expected[40:44] = (33).to_bytes(4, 'little')
        self.assertEqual(image, expected)
        self.assertEqual(set(recipe['functions']), {'ctor', 'helper'})

    def test_generated_fill_body_authenticated_independent_of_name(self):
        recipe = self.extract('''
  call void @arbitrary_fill_identity(ptr %p, i8 90, i64 63, i1 false)
  ret void''', self.fill)
        image = bytearray([0xa5] * 64)
        cold_initializer.apply(image, 0, 0x1000, recipe)
        self.assertEqual(image, b'Z' * 63 + b'\xa5')
        self.extract('''
  call void @arbitrary_fill_identity(ptr %p, i8 90, i64 63, i1 false)
  ret void''', self.fill.replace('72340172838076673', '0'), ok=False)

    def test_global_write_and_global_pointer_rejected(self):
        for body in ['store i64 0, ptr @g, align 8', 'store ptr @g, ptr %p, align 8']:
            self.extract(body + '\nret void', '@g = global i64 0', ok=False)

    def test_dynamic_gep_load_and_atomic_rejected(self):
        for body in ['%x = load i64, ptr %p\nstore i64 %x, ptr %p',
                     'store atomic i64 0, ptr %p monotonic, align 8',
                     '%q = getelementptr i8, ptr %p, i64 65\nstore i8 0, ptr %q']:
            self.extract(body + '\nret void', ok=False)

    def test_call_branch_and_recursion_rejected(self):
        self.extract('call void @external(ptr %p)\nret void', 'declare void @external(ptr)', ok=False)
        self.extract('call void @ctor(ptr %p)\nret void', ok=False)
        self.extract('call void @terminal(ptr %p) noreturn\nret void',
                     'define void @terminal(ptr %p) { ret void }', ok=False)
        self.extract('br label %next\nnext:\nret void', ok=False)

    def test_bad_bounds_alignment_and_address_space_rejected(self):
        self.extract('store i64 0, ptr %p, align 32\nret void', ok=False)
        self.extract('%q = getelementptr i8, ptr %p, i64 63\nstore i64 0, ptr %q, align 1\nret void', ok=False)
        self.extract('store i64 0, ptr addrspace(1) %p, align 8\nret void', declaration='ptr addrspace(1) %p', ok=False)
        self.extract('store ptr inttoptr (i64 1 to ptr), ptr %p\nret void', ok=False)

    def test_malformed_ir_rejected(self):
        self.extract('%x = add i32 %x, 1\nret void', ok=False)

    def test_fill_bounds_and_volatile_contract_rejected(self):
        for count, volatile in [(65, 'false'), (64, 'true')]:
            self.extract(f'call void @arbitrary_fill_identity(ptr %p, i8 0, i64 {count}, i1 {volatile})\nret void', self.fill, ok=False)


if __name__ == '__main__':
    unittest.main()
