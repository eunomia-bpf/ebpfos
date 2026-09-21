"""Prove the two facts a BTF global-subprogram boundary needs, from the body.

A global subprogram is checked by prototype, not by inlining its body into the
caller, and its return type must be void/int/enum. Two things follow, and this
relation must supply both without weakening `arena_owned`:

* every pointer argument must be an *arena object pointer* (ARG_TAG_ARENA) --
  a pointer the body proves points at successor-owned memory, by dereferencing
  it (directly or through a GEP of it). A write-only out-parameter slot, a
  pointer whose word escapes or is scalarized, and a pointer that is only
  compared are all refused: the boundary checker trusts the prototype, so the
  body is the only evidence available;
* a pointer result must move to a trailing bounded arena out-parameter, which
  is expressible only when the signature can take the extra argument.

`arena_owned` keeps its stricter, unconditional meaning. A refused return
stays refused however convertible its signature is.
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


class SubprogramArenaBoundaryTests(unittest.TestCase):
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

    def records(self, body):
        source = self.path / 'input.ll'
        source.write_text(PRELUDE + body)
        result = subprocess.run([str(self.binary), str(source)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return {r['function']: r for r in
                json.loads(result.stdout)['arena_owned_pointer_returns']}

    # --- pointer arguments -------------------------------------------------

    def test_a_dereferenced_pointer_argument_is_an_arena_object(self):
        records = self.records('define ptr @f(ptr %p) {\n'
                               '  %w = load ptr, ptr %p\n  ret ptr %w\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [0])
        self.assertEqual(records['f']['argument_provenance'],
                         ['arena-object-argument:0'])

    def test_a_pointer_argument_dereferenced_through_a_gep_is_an_arena_object(
            self):
        records = self.records('define ptr @f(ptr %p, i64 %n) {\n'
                               '  %slot = getelementptr i8, ptr %p, i64 %n\n'
                               '  %w = load ptr, ptr %slot\n  ret ptr %w\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [0])

    def test_a_store_through_a_pointer_argument_is_an_arena_object(self):
        # Writing through the pointer (a bounded out-parameter slot) is a real
        # access at the argument's address, so it witnesses an owned object.
        records = self.records('define ptr @f(ptr %slot) {\n'
                               '  store i64 7, ptr %slot\n'
                               '  ret ptr @object\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [0])
        self.assertEqual(records['f']['argument_provenance'],
                         ['arena-object-argument:0'])

    def test_an_unused_pointer_argument_is_refused(self):
        records = self.records('define ptr @f(ptr %p, ptr %unused) {\n'
                               '  %w = load ptr, ptr %p\n  ret ptr %w\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [0])
        self.assertIn('argument-unproved:1',
                      records['f']['argument_provenance'])

    def test_a_pointer_whose_word_escapes_is_refused(self):
        records = self.records('define ptr @f(ptr %p) {\n'
                               '  %a = getelementptr i8, ptr @object, i64 8\n'
                               '  store ptr %p, ptr %a\n  ret ptr @object\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [])
        self.assertIn('argument-escapes:0',
                      records['f']['argument_provenance'])

    def test_a_scalarized_pointer_argument_is_refused(self):
        records = self.records('define ptr @f(ptr %p) {\n'
                               '  %v = ptrtoint ptr %p to i64\n'
                               '  %q = inttoptr i64 %v to ptr\n'
                               '  %w = load ptr, ptr %q\n  ret ptr %w\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [])
        self.assertIn('argument-scalarized:0',
                      records['f']['argument_provenance'])

    def test_a_compared_only_pointer_argument_is_refused(self):
        records = self.records('define ptr @f(ptr %p) {\n'
                               '  %n = icmp eq ptr %p, null\n'
                               '  %r = select i1 %n, ptr @object, ptr %p\n'
                               '  ret ptr %r\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [])

    def test_only_the_dereferenced_argument_is_recorded(self):
        # The recorded index is the argument's own position, not its rank
        # among pointers.
        records = self.records('define ptr @f(i64 %n, ptr %p, ptr %unused) {\n'
                               '  %w = load ptr, ptr %p\n  ret ptr %w\n}\n')
        self.assertEqual(records['f']['arena_pointer_arguments'], [1])

    # --- pointer results at the boundary -----------------------------------

    def test_an_owned_pointer_result_moves_to_a_trailing_slot(self):
        records = self.records('define ptr @f(ptr %p, i64 %n) {\n'
                               '  %w = load ptr, ptr %p\n  ret ptr %w\n}\n')
        self.assertIs(records['f']['boundary_arena_owned_result'], True)
        self.assertEqual(records['f']['boundary_result_out_parameter_index'], 2)

    def test_a_full_argument_list_cannot_take_an_out_parameter(self):
        records = self.records(
            'define ptr @f(ptr %a, i64 %b, i64 %c, i64 %d, i64 %e) {\n'
            '  %w = load ptr, ptr %a\n  ret ptr %w\n}\n')
        self.assertIs(records['f']['boundary_arena_owned_result'], False)
        self.assertEqual(records['f']['boundary_result_out_parameter_index'],
                         -1)

    def test_a_vararg_signature_cannot_take_an_out_parameter(self):
        records = self.records('define ptr @f(ptr %a, ...) {\n'
                               '  %w = load ptr, ptr %a\n  ret ptr %w\n}\n')
        self.assertIs(records['f']['boundary_arena_owned_result'], False)
        self.assertEqual(records['f']['boundary_result_out_parameter_index'],
                         -1)

    def test_a_refused_return_stays_refused_however_convertible(self):
        # The signature has room for the slot, but the returned address is
        # computed, so `arena_owned` is false and the boundary fact with it.
        records = self.records('define ptr @f(i64 %v) {\n'
                               '  %p = inttoptr i64 %v to ptr\n  ret ptr %p\n}\n')
        self.assertIs(records['f']['arena_owned'], False)
        self.assertIs(records['f']['boundary_arena_owned_result'], False)
        self.assertEqual(records['f']['boundary_result_out_parameter_index'],
                         -1)

    def test_a_demoted_forward_clears_the_boundary_fact(self):
        # A forward that depends on a function outside the certified set is
        # demoted to refused by the call-graph closure; the boundary fact is
        # conditional on ownership, so it must fall too rather than stay true
        # over an object that is no longer certified.
        records = self.records('define ptr @bottom(i64 %v) {\n'
                               '  %p = inttoptr i64 %v to ptr\n  ret ptr %p\n}\n'
                               'define ptr @top() {\n'
                               '  %p = call ptr @bottom(i64 8)\n  ret ptr %p\n}\n')
        self.assertIs(records['top']['arena_owned'], False)
        self.assertIs(records['top']['boundary_arena_owned_result'], False)
        self.assertEqual(records['top']['boundary_result_out_parameter_index'],
                         -1)

    def test_forwarding_an_owned_result_keeps_the_boundary_fact(self):
        records = self.records('define ptr @inner() {\n  ret ptr @object\n}\n'
                               'define ptr @f() {\n'
                               '  %p = call ptr @inner()\n  ret ptr %p\n}\n')
        self.assertIs(records['f']['boundary_arena_owned_result'], True)
        self.assertEqual(records['f']['boundary_result_out_parameter_index'], 0)

    # --- relation scope and schema -----------------------------------------

    def test_a_non_pointer_result_gets_no_record(self):
        records = self.records('define i64 @f(ptr %p) {\n'
                               '  %w = load i64, ptr %p\n  ret i64 %w\n}\n')
        self.assertEqual(records, {})

    def test_every_record_states_the_contract_and_the_new_fields(self):
        records = self.records('define ptr @a(ptr %p) {\n'
                               '  %w = load ptr, ptr %p\n  ret ptr %w\n}\n'
                               'define ptr @b(ptr %p, i64 %n) {\n'
                               '  %w = load ptr, ptr %p\n  ret ptr %w\n}\n')
        self.assertEqual(list(records), sorted(records))
        for record in records.values():
            self.assertEqual(record['relation_kind'],
                             'arena-owned-pointer-return')
            self.assertIs(record['fail_closed_on_ambiguity'], True)
            self.assertIsInstance(record['arena_pointer_arguments'], list)
            self.assertIsInstance(record['argument_provenance'], list)
            self.assertIsInstance(record['boundary_arena_owned_result'], bool)
            self.assertIsInstance(record['boundary_result_out_parameter_index'],
                                  int)


if __name__ == '__main__':
    unittest.main(verbosity=2)
