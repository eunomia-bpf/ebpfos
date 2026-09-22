"""What a loop cut would have to carry, and what it may not claim.

A loop whose trip count is bounded but exceeds the verifier's unroll budget
cannot be lowered to one pass, and deleting its back edge would change
semantics. The honest artefact for such a loop is a description of the cut: the
live recurrences, the pointer provenance, the resource and mapping ownership,
the ordered effect set, and every early-exit destination.

Two directions matter and both are pinned here.

  * Positively, a loop whose crossing values are all scalars or
    authenticated arena offsets is reported as a decomposition candidate, with
    its early exits, effect order, and block accounting taken from the body.
  * Negatively, a loop that carries live pointer state -- the page and local
    mapping of a chunked copy -- is reported *unresolved*. The record must never
    present that state as transportable, because a caller frame has no
    representation for it, and the record must never remove or rewrite a back
    edge: the transform is authentication only.

The record is also not a bounded-loop proof. It appears in no projection key,
so it cannot silence the obligation the generator already reports.
"""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'

PRELUDE = 'target datalayout = "e-m:e-p270:32:32-i64:64-n8:16:32:64-S128"\n'


class ContinuationBoundaryTests(unittest.TestCase):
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
  std::vector<ContinuationBoundary> boundaries =
      discover_continuation_boundaries(m);
  std::ostringstream out;
  emit_continuation_boundaries(out, boundaries);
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

    def boundaries(self, body):
        source = self.path / 'module.ll'
        source.write_text(PRELUDE + body)
        done = subprocess.run([str(self.binary), str(source)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)['continuation_boundaries']

    def only(self, body):
        records = self.boundaries(body)
        self.assertEqual(len(records), 1, records)
        return records[0]

    # -- positive: an arena-offset cursor loop is a candidate --------------

    def test_scalar_cursor_loop_is_a_decomposition_candidate(self):
        record = self.only('''
define void @cursor_loop(ptr %base, i64 %length) {
entry:
  br label %header
header:
  %index = phi i64 [ 0, %entry ], [ %next, %latch ]
  %more = icmp ult i64 %index, %length
  br i1 %more, label %body, label %exit
body:
  %slot = getelementptr i8, ptr %base, i64 %index
  store volatile i8 0, ptr %slot
  br label %latch
latch:
  %next = add nuw nsw i64 %index, 1
  br label %header, !llvm.loop !0
exit:
  ret void
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertTrue(record['decomposition_candidate'])
        self.assertEqual(record['resource_ownership'], 'sealed-linear-token')
        self.assertEqual(record['relation_kind'], 'continuation-boundary')
        self.assertEqual(record['transform'],
                         'authentication-only-no-ir-rewrite')
        self.assertTrue(record['fail_closed_on_ambiguity'])
        self.assertEqual(record['loop_metadata'], 'llvm.loop.mustprogress')
        self.assertEqual(record['entry_edge_count'], 1)
        self.assertGreater(record['early_exit_count'], 0)
        self.assertEqual(len(record['early_exit_destinations']),
                         record['early_exit_count'])
        self.assertEqual(len(record['early_exit_terminators']),
                         record['early_exit_count'])
        self.assertEqual(record['enclosing_cycle'], False)
        self.assertEqual(record['enclosing_backedge_kind'], 'none')
        self.assertGreater(record['loop_block_count'], 0)
        self.assertGreater(record['loop_instruction_count'], 0)
        self.assertTrue(record['identity'].startswith(
            'llvm-continuation-boundary:cursor_loop:'))
        # The index is an integer recurrence; the base is an arena-relative
        # pointer only when it is the loop's own parameter.
        kinds = {value['value_kind'] for value in record['transition_values']}
        self.assertIn('scalar', kinds)
        for value in record['transition_values']:
            self.assertFalse(value['unresolved'],
                             'a candidate may carry no unresolved value')
            self.assertTrue(value['scalar_recurrence']
                            or value['arena_relative']
                            or value['sealed_linear_token'])

    # -- negative: a live mapping keeps the cut unresolved -----------------

    def test_live_pointer_recurrence_is_unresolved_not_transportable(self):
        """A page carried across iterations has no caller-frame form."""
        record = self.only('''
declare ptr @alloc_page(i64)
define void @page_loop(i64 %length) {
entry:
  br label %header
header:
  %remaining = phi i64 [ %length, %entry ], [ %after, %latch ]
  %page = phi ptr [ null, %entry ], [ %next_page, %latch ]
  %mapped = phi ptr [ null, %entry ], [ %next_map, %latch ]
  %more = icmp ugt i64 %remaining, 0
  br i1 %more, label %body, label %exit
body:
  %next_page = call ptr @alloc_page(i64 %remaining)
  %next_map = getelementptr i8, ptr %next_page, i64 7
  store volatile i8 1, ptr %next_map
  br label %latch
latch:
  %after = sub nuw i64 %remaining, 1
  br label %header, !llvm.loop !0
exit:
  ret void
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        self.assertFalse(record['decomposition_candidate'])
        self.assertEqual(record['resource_ownership'],
                         'unresolved-live-resource')
        unresolved = [value for value in record['transition_values']
                      if value['unresolved']]
        self.assertTrue(unresolved, record['transition_values'])
        for value in unresolved:
            self.assertIn(value['value_kind'], {'live-pointer', 'aggregate'})
            self.assertEqual(value['role'], 'resource-or-mapping-ownership')
            self.assertFalse(value['scalar_recurrence'])
            self.assertFalse(value['arena_relative'])
            self.assertFalse(value['sealed_linear_token'])
        # The effect that consumes the live page is itself unresolved.
        self.assertTrue(any(effect['unresolved']
                            for effect in record['ordered_effects']))

    def test_the_transform_is_authentication_only(self):
        """No back edge may be removed or rewritten to make a loop finite."""
        body = '''
define void @cursor_loop(ptr %base, i64 %length) {
entry:
  br label %header
header:
  %index = phi i64 [ 0, %entry ], [ %next, %latch ]
  %more = icmp ult i64 %index, %length
  br i1 %more, label %body, label %exit
body:
  br label %latch
latch:
  %next = add nuw nsw i64 %index, 1
  br label %header, !llvm.loop !0
exit:
  ret void
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
'''
        record = self.only(body)
        self.assertEqual(record['transform'],
                         'authentication-only-no-ir-rewrite')
        self.assertNotIn('verifier_projection', record)
        self.assertNotIn('discharges_bounded_loop', record)
        # The discovery path never mutates: the same module reports the same
        # back edge twice.
        again = self.boundaries(body)
        self.assertEqual(again[0]['backedge_instruction_ordinal'],
                         record['backedge_instruction_ordinal'])
        self.assertEqual(again[0]['identity'], record['identity'])

    def test_effect_multiplicity_and_order_come_from_the_body(self):
        record = self.only('''
declare void @first_effect(ptr)
declare void @second_effect(ptr)
define void @effect_loop(ptr %base, i64 %length) {
entry:
  br label %header
header:
  %index = phi i64 [ 0, %entry ], [ %next, %latch ]
  %more = icmp ult i64 %index, %length
  br i1 %more, label %body, label %exit
body:
  %slot = getelementptr i8, ptr %base, i64 %index
  call void @first_effect(ptr %slot)
  call void @second_effect(ptr %slot)
  br label %latch
latch:
  %next = add nuw nsw i64 %index, 1
  br label %header, !llvm.loop !0
exit:
  ret void
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
''')
        calls = [(effect['callee'], effect['first_instruction_ordinal'])
                 for effect in record['ordered_effects']]
        names = [name for name, _ in calls]
        self.assertIn('first_effect', names)
        self.assertIn('second_effect', names)
        self.assertEqual(names.index('first_effect'),
                         names.index('second_effect') - 1)
        ordinals = [ordinal for _, ordinal in calls]
        self.assertEqual(ordinals, sorted(ordinals))
        for effect in record['ordered_effects']:
            self.assertGreaterEqual(effect['site_count'], 1)

    def test_a_loop_without_loop_metadata_is_not_a_boundary(self):
        """Only an authenticated loop is described; no guess is emitted."""
        records = self.boundaries('''
define void @plain_loop(i64 %length) {
entry:
  br label %header
header:
  %index = phi i64 [ 0, %entry ], [ %next, %latch ]
  %more = icmp ult i64 %index, %length
  br i1 %more, label %body, label %exit
body:
  br label %latch
latch:
  %next = add nuw nsw i64 %index, 1
  br label %header
exit:
  ret void
}
''')
        self.assertEqual(records, [])


if __name__ == '__main__':
    unittest.main()
