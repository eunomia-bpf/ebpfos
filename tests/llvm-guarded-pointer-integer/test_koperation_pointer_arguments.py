"""Authenticate pointers whose complete source use closure is KOperation-only."""

from pathlib import Path
import json
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'
DIGEST = 'a' * 64
PRELUDE = f'''target datalayout = "e-m:e-i64:64-n32:64-S128"
declare void @__ebpfos_koperation_{DIGEST}(ptr, i64)
declare void @outside(ptr)
'''


class KOperationPointerArgumentTests(unittest.TestCase):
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
  emit_koperation_pointer_arguments(
      out, discover_koperation_pointer_arguments(m));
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
        return json.loads(result.stdout)['koperation_pointer_arguments']

    def test_gep_consumed_only_by_koperation_is_authenticated(self):
        records = self.relations(
            f'define void @entry(ptr %p, i64 %n) {{\n'
            '  %q = getelementptr i8, ptr %p, i64 %n\n'
            f'  call void @__ebpfos_koperation_{DIGEST}(ptr %q, i64 %n)\n'
            '  ret void\n}\n')
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['function'], 'entry')
        self.assertEqual(records[0]['parameter_index'], 0)
        self.assertEqual(records[0]['descriptor_identities'],
                         ['sha256:' + DIGEST])
        self.assertEqual(records[0]['effect_ceiling'],
                         'authenticated-koperation-memory-access')

    def test_direct_load_is_not_a_handle_contract(self):
        self.assertEqual(self.relations(
            'define i8 @entry(ptr %p) {\n'
            '  %v = load i8, ptr %p\n  ret i8 %v\n}\n'), [])

    def test_escape_to_ordinary_call_is_rejected(self):
        self.assertEqual(self.relations(
            'define void @entry(ptr %p) {\n'
            '  call void @outside(ptr %p)\n  ret void\n}\n'), [])

    def test_one_ordinary_use_rejects_otherwise_koperation_only_pointer(self):
        self.assertEqual(self.relations(
            f'define void @entry(ptr %p) {{\n'
            f'  call void @__ebpfos_koperation_{DIGEST}(ptr %p, i64 8)\n'
            '  call void @outside(ptr %p)\n  ret void\n}\n'), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
