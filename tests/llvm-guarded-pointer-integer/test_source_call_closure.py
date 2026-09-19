"""What the workload root can actually call, derived from the source.

The packer decides which calls survive by a frame budget over every packed
component; it does not ask what the workload reaches. This computes the other
view so the two can be compared: from a named root, the transitive set of
functions the source can call, and how deep that is.

An indirect call contributes every address-taken function whose type matches
the call's signature. That is an over-approximation -- the safe direction for
deciding what must be preserved -- and it is derived from the module, never
from an allowlist or a profile. A function counts as address-taken when some
user of it is not merely the callee of a direct call.
"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'

PRELUDE = 'target datalayout = "e-m:e-p270:32:32-i64:64-n8:16:32:64-S128"\n'


class SourceCallClosureTests(unittest.TestCase):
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
  if (LLVMParseIRInContext(c, b, &m, &e)) { std::cerr << (e ? e : "parse") << "\\n"; return 2; }
  CallClosure closure = discover_call_closure(m, argv[2]);
  std::ostringstream out;
  emit_call_closure(out, closure);
  std::string body = out.str();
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

    def closure(self, body, root='root'):
        source = self.path / 'input.ll'
        source.write_text(PRELUDE + body)
        result = subprocess.run([str(self.binary), str(source), root],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)['source_call_closure']

    def test_a_direct_chain_is_followed_to_its_depth(self):
        record = self.closure('''define void @leaf() { ret void }
define void @mid() { call void @leaf() ret void }
define void @root() { call void @mid() ret void }
''')
        self.assertTrue(record['root_found'])
        self.assertEqual(record['function_count'], 3)
        self.assertEqual(record['maximum_call_depth'], 2)
        self.assertEqual(record['direct_edges'], 2)

    def test_a_declaration_is_not_entered(self):
        record = self.closure('''declare void @outside()
define void @root() { call void @outside() ret void }
''')
        self.assertEqual(record['function_count'], 1)
        self.assertEqual(record['maximum_call_depth'], 0)

    def test_an_unreached_function_is_not_in_the_closure(self):
        record = self.closure('''define void @elsewhere() { ret void }
define void @root() { ret void }
''')
        self.assertEqual(record['function_count'], 1)

    def test_recursion_terminates_and_its_expansion_adds_no_depth(self):
        """The self edge counts once; unrolling it would not terminate, and
        recursion depth is a separate obligation from the frame budget this
        measures."""
        record = self.closure('''define void @root() { call void @root() ret void }
''')
        self.assertEqual(record['function_count'], 1)
        self.assertEqual(record['maximum_call_depth'], 1)

    def test_a_cycle_between_two_functions_terminates(self):
        record = self.closure('''define void @a() { call void @root() ret void }
define void @root() { call void @a() ret void }
''')
        self.assertEqual(record['function_count'], 2)
        self.assertLessEqual(record['maximum_call_depth'], 2)

    def test_a_missing_root_reports_itself(self):
        record = self.closure('define void @root() { ret void }', root='absent')
        self.assertFalse(record['root_found'])
        self.assertEqual(record['function_count'], 0)

    # --- indirect targets --------------------------------------------------

    def test_an_indirect_call_reaches_matching_address_taken_functions(self):
        record = self.closure('''@table = internal global ptr @handler
define void @handler() { ret void }
define void @other_signature(i64 %x) { ret void }
define void @root() {
  %f = load ptr, ptr @table
  call void %f()
  ret void
}
''')
        self.assertEqual(record['indirect_sites'], 1)
        self.assertEqual(record['indirect_edges'], 1)
        self.assertEqual(record['function_count'], 2)
        self.assertEqual(record['indirect_target_rule'],
                         'address-taken-with-matching-signature')

    def test_a_function_only_ever_called_directly_is_not_a_target(self):
        record = self.closure('''@table = internal global ptr @taken
define void @taken() { ret void }
define void @never_taken() { ret void }
define void @root() {
  call void @never_taken()
  %f = load ptr, ptr @table
  call void %f()
  ret void
}
''')
        self.assertEqual(record['indirect_edges'], 1)
        # root + never_taken (direct) + taken (indirect); the directly called
        # one is not also an indirect target.
        self.assertEqual(record['function_count'], 3)
        self.assertEqual(record['address_taken_candidates'], 1)

    def test_passing_a_function_as_an_argument_takes_its_address(self):
        record = self.closure('''declare void @use(ptr)
define void @callback() { ret void }
define void @root() {
  call void @use(ptr @callback)
  %f = load ptr, ptr null
  call void %f()
  ret void
}
''')
        self.assertEqual(record['indirect_edges'], 1)

    def test_indirect_depth_is_counted(self):
        record = self.closure('''@table = internal global ptr @handler
define void @deep() { ret void }
define void @handler() { call void @deep() ret void }
define void @root() {
  %f = load ptr, ptr @table
  call void %f()
  ret void
}
''')
        self.assertEqual(record['maximum_call_depth'], 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
