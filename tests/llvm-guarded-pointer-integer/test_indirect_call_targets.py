"""Which functions an indirect call can actually reach.

Matching a call only by signature answers "which functions have this type".
On the successor image that is about 155 per site and decides nothing. This
asks the flow question instead: resolve the called pointer to a coordinate --
a named struct field, or a global dispatch array -- and collect the functions
the module actually places at that coordinate, by store or by initializer.

The result has to stay an over-approximation, because dropping a reachable
callee would let the dispatcher miss a call the workload really makes. Two
rules keep it one:

  * a function whose address goes somewhere unattributable -- handed to a
    call as data, stored through an address that cannot be named -- is
    escaped, and joins every signature-compatible site.
  * a call whose pointer resolves to no coordinate reports field_resolved
    false and keeps the whole signature bound.

`precise` reports which of the two happened; it never gates whether the set
may be used. These tests pin the positive direction (a field's own stores are
found, across stores and initializers) and the negative direction (nothing
that escapes or aliases is silently dropped).
"""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'

PRELUDE = 'target datalayout = "e-m:e-p270:32:32-i64:64-n8:16:32:64-S128"\n'

OPS = '%struct.ops = type { ptr, ptr, i64 }\n'


class IndirectCallTargetTests(unittest.TestCase):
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
  emit_indirect_call_targets(out, discover_indirect_call_targets(m));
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

    def sites(self, body):
        source = self.path / 'module.ll'
        source.write_text(PRELUDE + body)
        done = subprocess.run([str(self.binary), str(source)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)['indirect_call_targets']

    def only(self, body):
        sites = self.sites(body)
        self.assertEqual(len(sites), 1, sites)
        return sites[0]

    # -- positive: the field's own stores are the target set ---------------

    def test_store_into_field_is_the_target(self):
        site = self.only(OPS + '''
define void @handler() { ret void }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @handler, ptr %s
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertTrue(site['field_resolved'])
        self.assertEqual(site['field'], 'struct.ops+0')
        self.assertEqual(site['field_targets'], ['handler'])
        self.assertTrue(site['precise'])

    def test_distinct_fields_do_not_share_targets(self):
        sites = self.sites(OPS + '''
define void @first() { ret void }
define void @second() { ret void }
define void @install(ptr %o) {
  %a = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @first, ptr %a
  %b = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 1
  store ptr @second, ptr %b
  ret void
}
define void @call_first(ptr %o) {
  %a = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %a
  call void %f()
  ret void
}
define void @call_second(ptr %o) {
  %b = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 1
  %f = load ptr, ptr %b
  call void %f()
  ret void
}
''')
        by_caller = {s['caller']: s for s in sites}
        self.assertEqual(by_caller['call_first']['field_targets'], ['first'])
        self.assertEqual(by_caller['call_second']['field_targets'], ['second'])
        # Both have the same signature, so signature matching alone would have
        # merged them; the field keeps them apart.
        self.assertEqual(by_caller['call_first']['signature_upper_bound'], 2)

    def test_global_initializer_populates_the_field(self):
        site = self.only(OPS + '''
define void @from_init() { ret void }
@table = global %struct.ops { ptr @from_init, ptr null, i64 7 }
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(site['field_targets'], ['from_init'])
        self.assertTrue(site['precise'])

    def test_nested_literal_struct_keeps_the_enclosing_coordinate(self):
        # C anonymous unions lower to a literal struct with no name of its
        # own, but the function inside still lands at a fixed offset of the
        # named struct -- which is the coordinate the call site resolves to.
        site = self.only('''
%struct.outer = type { i64, { ptr, ptr } }
define void @inner_handler() { ret void }
@instance = global %struct.outer { i64 0, { ptr, ptr } { ptr @inner_handler, ptr null } }
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.outer, ptr %o, i32 0, i32 1, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(site['field'], 'struct.outer+8')
        self.assertEqual(site['field_targets'], ['inner_handler'])

    def test_dispatch_array_is_its_own_coordinate(self):
        # A syscall-table style global: the index is dynamic, so no single
        # element can be named, but the array as a whole still bounds the set.
        site = self.only('''
define void @sys_a() { ret void }
define void @sys_b() { ret void }
@calls = global [2 x ptr] [ptr @sys_a, ptr @sys_b]
define void @dispatch(i64 %n) {
  %s = getelementptr inbounds [2 x ptr], ptr @calls, i64 0, i64 %n
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertTrue(site['field_resolved'])
        self.assertEqual(site['field'], '@calls+0')
        self.assertEqual(site['field_targets'], ['sys_a', 'sys_b'])

    def test_field_never_written_has_no_targets(self):
        site = self.only(OPS + '''
define i64 @unrelated(i64 %x) { ret i64 %x }
@keep = global ptr @unrelated
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 1
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertTrue(site['field_resolved'])
        # @unrelated escapes through a bare-pointer global, but it has a
        # different signature, so it cannot be what this call reaches and the
        # field is left provably empty -- the dispatcher may fail closed.
        self.assertEqual(site['field_targets'], [])
        self.assertEqual(site['escaped_targets'], [])
        self.assertTrue(site['precise'])

    # -- negative: nothing reachable is silently dropped -------------------

    def test_function_passed_as_data_joins_every_matching_site(self):
        site = self.only(OPS + '''
declare void @register(ptr)
define void @callback() { ret void }
define void @escape_it() {
  call void @register(ptr @callback)
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        # Nothing is stored into the field, but @callback went somewhere this
        # analysis cannot follow, so it must still be considered reachable.
        self.assertEqual(site['field_targets'], [])
        self.assertEqual(site['escaped_targets'], ['callback'])
        self.assertFalse(site['precise'])

    def test_store_through_unnamed_address_escapes_rather_than_vanishes(self):
        site = self.only(OPS + '''
define void @hidden() { ret void }
define void @install(ptr %opaque) {
  store ptr @hidden, ptr %opaque
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(site['escaped_targets'], ['hidden'])
        self.assertFalse(site['precise'])

    def test_escaped_target_is_added_even_when_the_field_has_its_own(self):
        site = self.only(OPS + '''
declare void @register(ptr)
define void @known() { ret void }
define void @loose() { ret void }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @known, ptr %s
  call void @register(ptr @loose)
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(site['field_targets'], ['known'])
        self.assertEqual(site['escaped_targets'], ['loose'])
        self.assertFalse(site['precise'])

    def test_unresolvable_callee_keeps_the_signature_bound(self):
        site = self.only('''
define void @a() { ret void }
define void @b() { ret void }
@keep = global [2 x ptr] [ptr @a, ptr @b]
define void @dispatch(ptr %f) {
  call void %f()
  ret void
}
''')
        self.assertFalse(site['field_resolved'])
        self.assertFalse(site['precise'])
        self.assertEqual(site['signature_upper_bound'], 2)
        # No field was claimed, so a consumer must fall back to the bound
        # rather than read an empty set as "unreachable".
        self.assertEqual(site['field_targets'], [])

    def test_direct_call_is_not_an_indirect_site_and_does_not_escape(self):
        sites = self.sites('''
define void @callee() { ret void }
define void @caller() {
  call void @callee()
  ret void
}
''')
        self.assertEqual(sites, [])

    def test_link_level_globals_do_not_invent_reachability(self):
        # llvm.compiler.used and .discard.addressable exist only to stop the
        # linker dropping a symbol; neither is ever loaded at runtime.
        site = self.only(OPS + '''
define void @kept() { ret void }
@llvm.compiler.used = appending global [1 x ptr] [ptr @kept], section "llvm.metadata"
@__UNIQUE_ID_addressable_kept = internal global ptr @kept, section ".discard.addressable"
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(site['field_targets'], [])
        self.assertEqual(site['escaped_targets'], [])

    def test_every_site_is_addressable_and_carries_its_rule(self):
        sites = self.sites(OPS + '''
define void @h() { ret void }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @h, ptr %s
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  %g = load ptr, ptr %s
  call void %g()
  ret void
}
''')
        self.assertEqual(len(sites), 2)
        self.assertNotEqual(sites[0]['call_instruction_ordinal'],
                            sites[1]['call_instruction_ordinal'])
        self.assertEqual(len({s['identity'] for s in sites}), 2)
        for site in sites:
            self.assertEqual(site['relation_kind'], 'indirect-call-targets')
            self.assertEqual(site['transform'],
                             'authentication-only-no-ir-rewrite')
            self.assertTrue(site['fail_closed_on_ambiguity'])


if __name__ == '__main__':
    unittest.main()
