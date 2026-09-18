"""Exercise the production guarded pointer/integer conversion relation on real parsed IR.

The relation authenticates the two source facts a canonical-BPF pointer-copy
scalarization needs at a `ptrtoint` of a function parameter: that every entry
path to the conversion crosses an edge proving the parameter non-NULL, and that
the integer it produces never becomes a dereferenced pointer. Most tests below
are a way that proof can fail, so a wrong answer is a missing refusal rather
than a missing feature.
"""
from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_successor_image  # noqa: E402

PRELUDE = '''target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
@vmemmap_base = external global i64
@obj = internal global [64 x i8] zeroinitializer
@arena = external addrspace(1) global i8
%struct.page = type { i64, i64, i32 }
declare noalias ptr @kmalloc(i64)
declare void @sink(i64)
'''

# How @kfree consumes the conversion in the authenticated
# successor.resolved.ll: the integer only indexes a getelementptr whose base is
# an unrelated global, so it never materializes a pointer of its own.
CONSUME = '''  %base = load i64, ptr @vmemmap_base, align 8
  %vmemmap = inttoptr i64 %base to ptr
  %pfn = lshr i64 %address, 12
  %page = getelementptr %struct.page, ptr %vmemmap, i64 %pfn
  store volatile i64 0, ptr %page, align 8
'''


def guarded(compare, nonnull_label):
    """The real @kfree prologue shape, parameterised by its guard."""
    other = 'done' if nonnull_label == 'convert' else 'convert'
    return f'''define void @convert(ptr noundef %p) {{
entry:
  %guard = {compare}
  br i1 %guard, label %{nonnull_label}, label %{other}
convert:
  %address = ptrtoint ptr %p to i64
{CONSUME}  br label %done
done:
  ret void
}}
'''


GUARDED_CONVERSION = guarded('icmp ult ptr %p, inttoptr (i64 17 to ptr)',
                             'done')


class DriverFixture(unittest.TestCase):
    """Compiles the production pass once for both suites below."""

    tmp = None

    @classmethod
    def setUpClass(cls):
        if DriverFixture.tmp is not None:
            return
        DriverFixture.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(DriverFixture.tmp.name)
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
  emit_guarded_pointer_integer_conversions(
      out, discover_guarded_pointer_integer_conversions(m));
  const std::string body = out.str();
  std::cout << "{" << body.substr(0, body.rfind(',')) << "}";
  return 0;
}
''')
        DriverFixture.path = cls.path
        DriverFixture.binary = cls.path / 'driver'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++-18', '-std=c++17', '-I', str(PASS.parent),
                        str(driver), *flags, '-l:libLLVM.so.18.1', '-O1',
                        '-o', str(DriverFixture.binary)], check=True)

    def relations(self, body):
        source = self.path / 'input.ll'
        source.write_text(PRELUDE + body)
        output = subprocess.run([str(self.binary), str(source)],
                                capture_output=True, text=True)
        self.assertEqual(output.returncode, 0, output.stderr)
        return json.loads(output.stdout)['guarded_pointer_integer_conversions']

    def only(self, body):
        relations = self.relations(body)
        self.assertEqual(len(relations), 1, relations)
        return relations[0]

    def callers(self, body):
        return {record['function']: record
                for record in self.only(body)['callers']}


class GuardedPointerIntegerTests(DriverFixture):
    # --- the proved shape -------------------------------------------------

    def test_guarded_conversion_is_authenticated(self):
        relation = self.only(GUARDED_CONVERSION)
        self.assertEqual(relation['function'], 'convert')
        self.assertEqual(relation['parameter_index'], 0)
        self.assertEqual(relation['conversion_instruction_ordinal'], 3)
        self.assertEqual(relation['guard_compare_instruction_ordinal'], 1)
        self.assertEqual(relation['guard_branch_instruction_ordinal'], 2)
        self.assertEqual(relation['guard_predicate'], 'ult')
        self.assertEqual(relation['guard_lower_bound'], 17)
        self.assertEqual(relation['guard_nonnull_successor_index'], 1)
        self.assertEqual(relation['guard_relation'],
                         'every-entry-path-to-conversion-crosses-nonnull-edge')
        self.assertEqual(relation['integer_use_closure'],
                         'scalar-only-getelementptr-index')
        self.assertEqual(relation['transform'],
                         'authentication-only-no-ir-rewrite')
        self.assertEqual(relation['identity'],
                         'llvm-guarded-pointer-integer-conversion:convert:0:3')

    def test_getelementptr_index_use_is_reported_not_waved_through(self):
        """The index does determine a dereferenced address. The relation must
        count it and name the base address space rather than claim the value
        cannot reach memory; only the canonical-BPF consumer can prove the
        access carries no value-dependent bound."""
        relation = self.only(GUARDED_CONVERSION)
        self.assertEqual(relation['integer_use_instruction_count'], 1)
        self.assertEqual(relation['integer_use_closure'],
                         'scalar-only-getelementptr-index')
        self.assertEqual(relation['address_influencing_gep_count'], 1)
        self.assertEqual(relation['address_influencing_base_address_spaces'],
                         [0])

    def test_conversion_that_never_reaches_an_address_says_so(self):
        relation = self.only(
            'define i1 @convert(ptr %p) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  %high = icmp ugt i64 %address, 4096\n'
            '  br label %done\n'
            'done:\n'
            '  %result = phi i1 [ 0, %entry ], [ %high, %convert ]\n'
            '  ret i1 %result\n}\n')
        self.assertEqual(relation['integer_use_closure'],
                         'scalar-only-no-address-influence')
        self.assertEqual(relation['address_influencing_gep_count'], 0)
        self.assertEqual(relation['address_influencing_base_address_spaces'],
                         [])

    def test_nonzero_base_address_space_is_reported(self):
        relation = self.only(
            'define void @convert(ptr %p) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  %pfn = lshr i64 %address, 12\n'
            '  %slot = getelementptr i8, ptr addrspace(1) @arena, i64 %pfn\n'
            '  store volatile i8 0, ptr addrspace(1) %slot, align 1\n'
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n')
        self.assertEqual(relation['address_influencing_base_address_spaces'],
                         [1])

    def test_null_compare_guard_uses_the_false_edge(self):
        relation = self.only(guarded('icmp eq ptr %p, null', 'done'))
        self.assertEqual(relation['guard_predicate'], 'eq')
        self.assertEqual(relation['guard_lower_bound'], 1)
        self.assertEqual(relation['guard_nonnull_successor_index'], 1)

    def test_nonnull_compare_guard_uses_the_true_edge(self):
        relation = self.only(guarded('icmp ne ptr %p, null', 'convert'))
        self.assertEqual(relation['guard_predicate'], 'ne')
        self.assertEqual(relation['guard_nonnull_successor_index'], 0)

    def test_reversed_operand_order_is_normalised(self):
        relation = self.only(
            guarded('icmp ugt ptr inttoptr (i64 17 to ptr), %p', 'done'))
        self.assertEqual(relation['guard_predicate'], 'ugt')
        self.assertEqual(relation['guard_lower_bound'], 17)
        self.assertEqual(relation['guard_nonnull_successor_index'], 1)

    # --- refusals: the guard ----------------------------------------------

    def test_unguarded_conversion_is_refused(self):
        self.assertEqual(self.relations(
            'define void @convert(ptr %p) {\n'
            '  %address = ptrtoint ptr %p to i64\n'
            + CONSUME + '  ret void\n}\n'), [])

    def test_guard_after_the_conversion_is_refused(self):
        self.assertEqual(self.relations(
            'define void @convert(ptr %p) {\n'
            'entry:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            + CONSUME +
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %other\n'
            'other:\n'
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    def test_guard_on_another_value_is_refused(self):
        self.assertEqual(self.relations(
            'define void @convert(ptr %p, ptr %q) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %q, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            + CONSUME +
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    def test_second_path_bypassing_the_guard_is_refused(self):
        """The conversion block is also reachable without crossing the edge."""
        self.assertEqual(self.relations(
            'define void @convert(ptr %p, i1 %c) {\n'
            'entry:\n'
            '  br i1 %c, label %check, label %convert\n'
            'check:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            + CONSUME +
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    def test_signed_guard_is_refused(self):
        """A kernel virtual address is negative as a signed integer, so a
        signed bound proves nothing about NULL."""
        self.assertEqual(self.relations(
            guarded('icmp slt ptr %p, inttoptr (i64 17 to ptr)', 'done')), [])

    def test_zero_bounded_unsigned_guard_is_refused(self):
        """`%p <u 0` is never true, so its false edge proves nothing."""
        self.assertEqual(
            self.relations(guarded('icmp ult ptr %p, null', 'done')), [])

    def test_inequality_against_a_nonzero_constant_is_refused(self):
        """`%p != 17` leaves NULL on both edges."""
        self.assertEqual(self.relations(
            guarded('icmp ne ptr %p, inttoptr (i64 17 to ptr)', 'convert')),
            [])

    # --- refusals: the integer closure ------------------------------------

    def test_integer_result_becoming_a_pointer_is_refused(self):
        self.assertEqual(self.relations(
            'define void @convert(ptr %p) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  %alias = inttoptr i64 %address to ptr\n'
            '  %value = load volatile i64, ptr %alias, align 8\n'
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    def test_integer_result_escaping_through_a_call_is_refused(self):
        self.assertEqual(self.relations(
            'define void @convert(ptr %p) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  call void @sink(i64 %address)\n'
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    def test_integer_result_stored_to_memory_is_refused(self):
        self.assertEqual(self.relations(
            'define void @convert(ptr %p, ptr %out) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  store i64 %address, ptr %out, align 8\n'
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    def test_integer_result_returned_to_the_caller_is_refused(self):
        self.assertEqual(self.relations(
            'define i64 @convert(ptr %p) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  br label %done\n'
            'done:\n'
            '  %result = phi i64 [ 0, %entry ], [ %address, %convert ]\n'
            '  ret i64 %result\n}\n'), [])

    def test_getelementptr_base_use_is_refused(self):
        """Indexing is safe; being the base operand is not."""
        self.assertEqual(self.relations(
            'define void @convert(ptr %p) {\n'
            'entry:\n'
            '  %guard = icmp eq ptr %p, null\n'
            '  br i1 %guard, label %done, label %convert\n'
            'convert:\n'
            '  %address = ptrtoint ptr %p to i64\n'
            '  %alias = inttoptr i64 %address to ptr\n'
            '  %field = getelementptr i8, ptr %alias, i64 8\n'
            '  store volatile i64 0, ptr %field, align 8\n'
            '  br label %done\n'
            'done:\n'
            '  ret void\n}\n'), [])

    # --- per-call object identity -----------------------------------------

    def test_call_sites_are_classified_by_object_identity(self):
        body = GUARDED_CONVERSION + '''
define void @caller_null() {
  call void @convert(ptr null)
  ret void
}
define void @caller_global() {
  call void @convert(ptr @obj)
  ret void
}
define void @caller_field() {
  call void @convert(ptr getelementptr inbounds ([64 x i8], ptr @obj, i64 0, i64 8))
  ret void
}
define void @caller_allocated() {
  %q = call noalias ptr @kmalloc(i64 32)
  call void @convert(ptr %q)
  ret void
}
define void @caller_forwarded(ptr %q) {
  call void @convert(ptr %q)
  ret void
}
'''
        callers = self.callers(body)
        self.assertEqual(callers['caller_null']['argument_class'],
                         'null-constant')
        self.assertEqual(callers['caller_global']['object_identity'],
                         'global:obj')
        self.assertEqual(callers['caller_field']['object_identity'],
                         'global:obj')
        self.assertEqual(callers['caller_allocated']['object_identity'],
                         'call-result:kmalloc')
        self.assertEqual(callers['caller_forwarded']['object_identity'],
                         'parameter:caller_forwarded:0')
        relation = self.only(body)
        self.assertEqual(relation['call_site_count'], 5)
        self.assertEqual(relation['null_constant_call_site_count'], 1)
        self.assertEqual(relation['object_pointer_call_site_count'], 4)
        self.assertTrue(relation['nonnull_callers_pass_object_pointers'])

    def test_null_arm_of_a_select_does_not_weaken_the_caller(self):
        callers = self.callers(GUARDED_CONVERSION + '''
define void @caller_maybe_null(i1 %c) {
  %q = select i1 %c, ptr @obj, ptr null
  call void @convert(ptr %q)
  ret void
}
''')
        self.assertEqual(callers['caller_maybe_null']['argument_class'],
                         'object-pointer')
        self.assertEqual(callers['caller_maybe_null']['object_identity'],
                         'global:obj')

    def test_integer_derived_argument_is_reported_and_fails_the_aggregate(self):
        relation = self.only(GUARDED_CONVERSION + '''
define void @caller_tagged(i64 %bits) {
  %masked = and i64 %bits, -4
  %q = inttoptr i64 %masked to ptr
  call void @convert(ptr %q)
  ret void
}
''')
        caller, = relation['callers']
        self.assertEqual(caller['argument_class'], 'integer-derived-pointer')
        self.assertEqual(relation['integer_derived_call_site_count'], 1)
        self.assertFalse(relation['nonnull_callers_pass_object_pointers'])

    def test_weakest_class_wins_when_one_caller_has_two_call_sites(self):
        relation = self.only(GUARDED_CONVERSION + '''
define void @caller_mixed(i64 %bits) {
  call void @convert(ptr @obj)
  %q = inttoptr i64 %bits to ptr
  call void @convert(ptr %q)
  ret void
}
''')
        caller, = relation['callers']
        self.assertEqual(caller['call_count'], 2)
        self.assertEqual(caller['argument_class'], 'integer-derived-pointer')

    def test_address_taken_callee_fails_the_aggregate(self):
        relation = self.only(GUARDED_CONVERSION +
                             '@table = internal global ptr @convert\n')
        self.assertTrue(relation['address_taken'])
        self.assertFalse(relation['nonnull_callers_pass_object_pointers'])

    def test_unclassified_argument_records_why(self):
        relation = self.only(GUARDED_CONVERSION + '''
define void @caller_deep(i1 %a, i1 %b, i1 %c, i1 %d, i1 %e) {
  %one = select i1 %a, ptr @obj, ptr @obj
  %two = select i1 %b, ptr %one, ptr @obj
  %three = select i1 %c, ptr %two, ptr @obj
  %four = select i1 %d, ptr %three, ptr @obj
  %five = select i1 %e, ptr %four, ptr @obj
  call void @convert(ptr %five)
  ret void
}
''')
        caller, = relation['callers']
        self.assertEqual(caller['argument_class'], 'unclassified')
        self.assertEqual(caller['object_identity'],
                         'unclassified-depth-or-cycle')
        self.assertEqual(relation['unclassified_call_site_count'], 1)
        self.assertFalse(relation['nonnull_callers_pass_object_pointers'])

    # --- determinism -------------------------------------------------------

    def test_emission_is_byte_identical_across_runs(self):
        source = self.path / 'input.ll'
        source.write_text(PRELUDE + GUARDED_CONVERSION + '''
define void @second(ptr %q) {
  call void @convert(ptr %q)
  call void @convert(ptr @obj)
  ret void
}
define void @first() {
  call void @convert(ptr null)
  ret void
}
''')
        runs = {subprocess.check_output([str(self.binary), str(source)])
                for _ in range(3)}
        self.assertEqual(len(runs), 1)
        relation = json.loads(runs.pop())[
            'guarded_pointer_integer_conversions'][0]
        self.assertEqual([record['function'] for record in relation['callers']],
                         ['first', 'second'])


class GuardedPointerIntegerAdmissionTests(DriverFixture):
    """The image validator must accept exactly what the pass emits."""

    def validate(self, records):
        return target_successor_image.validate_guarded_pointer_integer_conversions(
            records)

    def emitted(self):
        return self.relations(GUARDED_CONVERSION + '''
define void @caller_global() {
  call void @convert(ptr @obj)
  ret void
}
define void @caller_null() {
  call void @convert(ptr null)
  ret void
}
''')

    def rejects(self, mutate):
        records = copy.deepcopy(self.emitted())
        mutate(records[0])
        with self.assertRaises(target_successor_image.ImageError):
            self.validate(records)

    def test_pass_output_is_admitted(self):
        records = self.emitted()
        self.assertEqual(self.validate(records), records)

    def test_absent_relation_is_admitted_as_empty(self):
        self.assertEqual(self.validate(None), [])

    def test_unknown_or_missing_field_is_refused(self):
        self.rejects(lambda record: record.update(extra_field=1))
        self.rejects(lambda record: record.pop('guard_predicate'))

    def test_restated_identity_must_match_its_own_fields(self):
        self.rejects(lambda record: record.update(parameter_index=1))

    def test_misreported_address_influence_is_refused(self):
        self.rejects(lambda record: record.update(
            integer_use_closure='scalar-only-no-address-influence'))
        self.rejects(lambda record: record.update(
            address_influencing_gep_count=0))
        self.rejects(lambda record: record.update(
            address_influencing_base_address_spaces=[]))
        self.rejects(lambda record: record.update(
            address_influencing_base_address_spaces=[1, 0]))

    def test_weakened_contract_string_is_refused(self):
        self.rejects(lambda record: record.update(
            transform='rewrite-ir'))
        self.rejects(lambda record: record.update(
            guard_relation='some-path-crosses-nonnull-edge'))
        self.rejects(lambda record: record.update(
            fail_closed_on_ambiguity=False))

    def test_signed_or_zero_guard_bound_is_refused(self):
        self.rejects(lambda record: record.update(guard_predicate='slt'))
        self.rejects(lambda record: record.update(guard_lower_bound=0))

    def test_guard_after_the_conversion_is_refused(self):
        self.rejects(lambda record: record.update(
            guard_branch_instruction_ordinal=99))

    def test_call_census_that_does_not_close_is_refused(self):
        self.rejects(lambda record: record.update(call_site_count=7))
        self.rejects(lambda record: record['callers'].pop())

    def test_unordered_or_duplicated_callers_are_refused(self):
        self.rejects(lambda record: record['callers'].reverse())
        self.rejects(lambda record: record['callers'].__setitem__(
            1, dict(record['callers'][0])))

    def test_non_string_identity_fields_are_refused(self):
        self.rejects(lambda record: record.update(function=7))
        self.rejects(lambda record: record['callers'][0].update(
            object_identity=[]))

    def test_incomplete_caller_census_cannot_exceed_total(self):
        def overcount(record):
            record['callers_complete'] = False
            record['callers'][0]['call_count'] = record['call_site_count'] + 1
            record['nonnull_callers_pass_object_pointers'] = False
        self.rejects(overcount)

    def test_aggregate_claim_beyond_the_census_is_refused(self):
        def overclaim(record):
            record['unclassified_call_site_count'] = 1
            record['object_pointer_call_site_count'] -= 1
            record['nonnull_callers_pass_object_pointers'] = True
        self.rejects(overclaim)

    def test_aggregate_claim_with_an_address_taken_callee_is_refused(self):
        self.rejects(lambda record: record.update(address_taken=True))


if __name__ == '__main__':
    unittest.main(verbosity=2)
