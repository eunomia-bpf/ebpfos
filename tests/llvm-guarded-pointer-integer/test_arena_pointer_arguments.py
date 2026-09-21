"""Prove bounded arena argument access through complete internal call closure."""

from pathlib import Path
import json
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'
PRELUDE = '''target datalayout = "e-m:e-i64:64-n32:64-S128"
%object = type { i64, i32, [20 x i8] }
%other = type { i64, i64, i64, i64 }
@escaped = global ptr null
declare void @outside(ptr)
'''


class ArenaPointerArgumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        driver = cls.path / 'driver.cpp'
        driver.write_text('''#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef c = LLVMContextCreate();
  LLVMMemoryBufferRef b = nullptr; LLVMModuleRef m = nullptr; char *e = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &e)) return 2;
  if (LLVMParseIRInContext(c, b, &m, &e)) return 2;
  std::ostringstream out;
  emit_arena_pointer_arguments(
      out, discover_arena_pointer_arguments(m, 4294967296ULL, 4096),
      4294967296ULL, 4096);
  const std::string body = out.str();
  std::cout << "{" << body.substr(0, body.rfind(',')) << "}";
  return 0;
}
''')
        cls.binary = cls.path / 'driver'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++-18', '-std=c++17', '-I', str(PASS.parent),
                        str(driver), *flags, '-l:libLLVM.so.18.1', '-O1',
                        '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def relations(self, body):
        source = self.path / 'input.ll'
        source.write_text(PRELUDE + body)
        result = subprocess.run([str(self.binary), str(source)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)['arena_pointer_arguments']

    def test_constant_struct_access_and_internal_forwarding_are_bounded(self):
        records = self.relations(
            'define void @leaf(ptr %p) {\n'
            '  %field = getelementptr inbounds %object, ptr %p, i64 0, i32 1\n'
            '  store i32 7, ptr %field\n  ret void\n}\n'
            'define void @entry(ptr %p) {\n'
            '  call void @leaf(ptr %p)\n  ret void\n}\n')
        by_function = {record['function']: record for record in records}
        self.assertEqual(by_function['entry']['verifier_object_span'], 32)
        self.assertEqual(by_function['entry']['mutability'],
                         'successor-owned-writable-arena')
        self.assertEqual(by_function['entry']['effect_ceiling'],
                         'bounded-arena-read-write')
        self.assertEqual(by_function['entry']['object_type'], '%object = type { i64, i32, [20 x i8] }')

    def test_equal_extent_incompatible_forwarded_types_are_rejected(self):
        records = self.relations(
            'define void @leaf(ptr %p) {\n'
            '  %field = getelementptr inbounds %object, ptr %p, i64 0, i32 1\n'
            '  store i32 7, ptr %field\n  ret void\n}\n'
            'define void @entry(ptr %p) {\n'
            '  %field = getelementptr inbounds %other, ptr %p, i64 0, i32 1\n'
            '  store i64 9, ptr %field\n'
            '  call void @leaf(ptr %p)\n  ret void\n}\n')
        by_function = {record['function']: record for record in records}
        self.assertNotIn('entry', by_function)
        self.assertIn('leaf', by_function)

    def test_dynamic_gep_is_rejected(self):
        records = self.relations(
            'define i8 @entry(ptr %p, i64 %i) {\n'
            '  %q = getelementptr i8, ptr %p, i64 %i\n'
            '  %v = load i8, ptr %q\n  ret i8 %v\n}\n')
        self.assertNotIn('entry', {record['function'] for record in records})

    def test_external_escape_is_rejected(self):
        records = self.relations(
            'define void @entry(ptr %p) {\n'
            '  call void @outside(ptr %p)\n  ret void\n}\n')
        self.assertEqual(records, [])

    def test_storing_pointer_value_is_rejected(self):
        records = self.relations(
            'define void @entry(ptr %p) {\n'
            '  store ptr %p, ptr @escaped\n  ret void\n}\n')
        self.assertEqual(records, [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
