"""Certify, per function, that a returned pointer is a successor-owned object.

The packer models a dropped pointer-returning call with one shared stub, and
the value that stub returns asserts a representation. Returning a stored
pointer word is right exactly when the callee really does return an object the
successor owns; the `ptr` return type alone does not say that. This relation
decides it from the source.

The interesting property is the call-graph closure: a return that forwards
another function's result is certified only if that function is, to a
fixpoint. Without it, a chain ending in an external call or a computed address
would certify itself.
"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'

PRELUDE = '''target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
@object = internal global [64 x i8] zeroinitializer
declare ptr @outside(i64)
'''


class ArenaOwnedPointerReturnTests(unittest.TestCase):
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
  std::ostringstream out;
  emit_arena_owned_pointer_returns(out, discover_arena_owned_pointer_returns(m));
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

    def owned(self, body):
        source = self.path / 'input.ll'
        source.write_text(PRELUDE + body)
        result = subprocess.run([str(self.binary), str(source)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return {r['function']: r for r in
                json.loads(result.stdout)['arena_owned_pointer_returns']}

    def test_a_successor_global_is_owned(self):
        records = self.owned('define ptr @f() {\n  ret ptr @object\n}\n')
        self.assertTrue(records['f']['arena_owned'])
        self.assertEqual(records['f']['return_provenance'],
                         ['successor-global:object'])

    def test_a_stored_pointer_word_is_owned(self):
        records = self.owned('define ptr @f(ptr %s) {\n'
                             '  %w = load ptr, ptr %s\n  ret ptr %w\n}\n')
        self.assertTrue(records['f']['arena_owned'])

    def test_null_is_owned(self):
        self.assertTrue(self.owned(
            'define ptr @f() {\n  ret ptr null\n}\n')['f']['arena_owned'])

    def test_a_computed_address_is_refused(self):
        records = self.owned('define ptr @f(i64 %v) {\n'
                             '  %p = inttoptr i64 %v to ptr\n  ret ptr %p\n}\n')
        self.assertFalse(records['f']['arena_owned'])
        self.assertEqual(records['f']['return_provenance'],
                         ['unowned-computed-address'])

    def test_linux_error_pointer_window_is_a_nondereferenceable_sentinel(self):
        records = self.owned(
            'define ptr @f(i1 %c) {\nentry:\n'
            '  br i1 %c, label %ok, label %error\n'
            'ok:\n  ret ptr @object\n'
            'error:\n  %p = inttoptr i64 -4095 to ptr\n  ret ptr %p\n}\n')
        self.assertTrue(records['f']['arena_owned'])
        self.assertIn('error-pointer-sentinel',
                      records['f']['return_provenance'])

    def test_value_below_linux_error_pointer_window_is_refused(self):
        records = self.owned(
            'define ptr @f() {\n'
            '  %p = inttoptr i64 -4096 to ptr\n  ret ptr %p\n}\n')
        self.assertFalse(records['f']['arena_owned'])
        self.assertEqual(records['f']['return_provenance'],
                         ['unowned-computed-address'])

    def test_an_external_result_is_refused(self):
        records = self.owned('define ptr @f() {\n'
                             '  %p = call ptr @outside(i64 8)\n  ret ptr %p\n}\n')
        self.assertFalse(records['f']['arena_owned'])

    def test_a_returned_parameter_is_refused(self):
        records = self.owned('define ptr @f(ptr %p) {\n  ret ptr %p\n}\n')
        self.assertFalse(records['f']['arena_owned'])

    def test_a_stack_slot_is_refused(self):
        records = self.owned('define ptr @f() {\n'
                             '  %a = alloca i64\n  ret ptr %a\n}\n')
        self.assertFalse(records['f']['arena_owned'])

    def test_every_return_must_be_owned(self):
        records = self.owned('define ptr @f(i1 %c, i64 %v) {\n'
                             'entry:\n  br i1 %c, label %a, label %b\n'
                             'a:\n  ret ptr @object\n'
                             'b:\n  %p = inttoptr i64 %v to ptr\n  ret ptr %p\n}\n')
        self.assertFalse(records['f']['arena_owned'])
        self.assertEqual(records['f']['return_count'], 2)

    # --- the call-graph closure -------------------------------------------

    def test_forwarding_an_owned_result_is_owned(self):
        records = self.owned('define ptr @inner() {\n  ret ptr @object\n}\n'
                             'define ptr @f() {\n'
                             '  %p = call ptr @inner()\n  ret ptr %p\n}\n')
        self.assertTrue(records['inner']['arena_owned'])
        self.assertTrue(records['f']['arena_owned'])
        self.assertEqual(records['f']['return_callees'], ['inner'])

    def test_forwarding_an_unowned_result_is_refused(self):
        records = self.owned('define ptr @inner(i64 %v) {\n'
                             '  %p = inttoptr i64 %v to ptr\n  ret ptr %p\n}\n'
                             'define ptr @f() {\n'
                             '  %p = call ptr @inner(i64 8)\n  ret ptr %p\n}\n')
        self.assertFalse(records['inner']['arena_owned'])
        self.assertFalse(records['f']['arena_owned'])

    def test_the_refusal_propagates_along_the_chain(self):
        records = self.owned('define ptr @bottom(i64 %v) {\n'
                             '  %p = inttoptr i64 %v to ptr\n  ret ptr %p\n}\n'
                             'define ptr @middle() {\n'
                             '  %p = call ptr @bottom(i64 8)\n  ret ptr %p\n}\n'
                             'define ptr @top() {\n'
                             '  %p = call ptr @middle()\n  ret ptr %p\n}\n')
        for function in ('bottom', 'middle', 'top'):
            self.assertFalse(records[function]['arena_owned'], function)

    def test_a_recursive_pair_of_owned_returns_stays_owned(self):
        records = self.owned('define ptr @a(i1 %c) {\n'
                             'entry:\n  br i1 %c, label %x, label %y\n'
                             'x:\n  ret ptr @object\n'
                             'y:\n  %p = call ptr @b(i1 %c)\n  ret ptr %p\n}\n'
                             'define ptr @b(i1 %c) {\n'
                             '  %p = call ptr @a(i1 %c)\n  ret ptr %p\n}\n')
        self.assertTrue(records['a']['arena_owned'])
        self.assertTrue(records['b']['arena_owned'])

    def test_a_declaration_gets_no_record(self):
        self.assertNotIn('outside', self.owned(
            'define ptr @f() {\n  ret ptr @object\n}\n'))

    def test_records_are_sorted_and_contract_stated(self):
        records = self.owned('define ptr @zeta() {\n  ret ptr @object\n}\n'
                             'define ptr @alpha() {\n  ret ptr @object\n}\n')
        self.assertEqual(list(records), sorted(records))
        for record in records.values():
            self.assertEqual(record['relation_kind'],
                             'arena-owned-pointer-return')
            self.assertEqual(record['transform'],
                             'authentication-only-no-ir-rewrite')
            self.assertIs(record['fail_closed_on_ambiguity'], True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
