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

    def test_a_site_says_which_module_its_ordinal_indexes(self):
        # The pass rewrites certified sites before writing the module out, so
        # an ordinal that did not name its coordinate system would silently
        # point into the wrong module. This driver does not rewrite, so
        # nothing is marked devirtualized.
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
        self.assertEqual(site['ordinal_module'], 'as-analysed')
        self.assertFalse(site['devirtualized'])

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


class GuardedDevirtualizationTests(unittest.TestCase):
    """Specialising a certified singleton site without trusting the analysis.

    Where a site can only reach one function, the call is still emitted as a
    load-and-jump: nothing downstream can see the callee, so it cannot be
    inlined and its frame cannot be counted against the call-depth budget.
    The rewrite adds a guarded direct arm and keeps the original instruction
    on the indirect arm, so if the target set were ever wrong -- an
    unattributable store, or a coordinate split by LLVM renaming a duplicate
    struct type at link time -- control takes the indirect edge and the
    original call runs. The transform is therefore correct on its own terms,
    not on the strength of the analysis; these tests pin both edges.
    """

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
  auto sites = discover_indirect_call_targets(m);
  auto applied = devirtualize_precise_indirect_calls(m, sites);
  char *err = nullptr;
  if (LLVMVerifyModule(m, 2, &err)) { std::cerr << (err ? err : "invalid") << "\\n"; return 4; }
  std::cerr << "devirtualized=" << applied.size() << "\\n";
  // Report what actually sits at each recorded transformed ordinal, walking
  // the written module fresh. A stale coordinate shows up as wrong text.
  for (auto &r : applied) {
    unsigned want[3] = {r.transformed_guard_instruction_ordinal,
                        r.transformed_direct_call_instruction_ordinal,
                        r.transformed_indirect_call_instruction_ordinal};
    for (unsigned k = 0; k < 3; ++k) {
      unsigned n = 0; std::string text = "<none>";
      for (LLVMBasicBlockRef bb = LLVMGetFirstBasicBlock(r.function); bb;
           bb = LLVMGetNextBasicBlock(bb))
        for (LLVMValueRef i = LLVMGetFirstInstruction(bb); i;
             i = LLVMGetNextInstruction(i))
          if (++n == want[k]) { char *t = LLVMPrintValueToString(i); text = t; }
      std::cerr << "AT " << r.caller << " " << r.source_call_instruction_ordinal
                << " " << k << " " << text << "\\n";
    }
  }
  LLVMPrintModuleToFile(m, argv[2], &err);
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

    def rewrite(self, body):
        """Rewrite a module; the driver fails unless the result verifies."""
        source = self.path / 'module.ll'
        source.write_text(PRELUDE + body)
        output = self.path / 'module.out.ll'
        done = subprocess.run(
            [str(self.binary), str(source), str(output)],
            capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        count = int(done.stderr.split('devirtualized=')[1].split()[0])
        self.located = {}
        for line in done.stderr.splitlines():
            if not line.startswith('AT '):
                continue
            _, caller, ordinal, slot, text = line.split(' ', 4)
            self.located[(caller, int(ordinal), int(slot))] = text.strip()
        return count, output.read_text()

    SINGLETON = OPS + '''
define i64 @only(i64 %x) { %r = mul i64 %x, 10 ret i64 %r }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @only, ptr %s
  ret void
}
define i64 @dispatch(ptr %o, i64 %v) {
entry:
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r = call i64 %f(i64 %v)
  %t = add i64 %r, 1
  ret i64 %t
}
'''

    def test_a_certified_singleton_becomes_a_guarded_direct_call(self):
        count, text = self.rewrite(self.SINGLETON)
        self.assertEqual(count, 1)
        self.assertIn('icmp eq ptr %f, @only', text)
        self.assertIn('call i64 @only(i64 %v)', text)

    def test_the_original_indirect_call_survives_on_the_other_edge(self):
        _, text = self.rewrite(self.SINGLETON)
        arm = text.split('ebpfos.indirect:')[1]
        self.assertIn('call i64 %f(i64 %v)', arm)

    def test_both_edges_produce_the_original_result(self):
        # The decisive case. Two named struct types with identical layout is
        # exactly what LLVM produces when it renames a duplicate type at link
        # time, and this module has both: @impostor is attributed to
        # struct.other+0, while @dispatch reads through struct.ops+0, so the
        # analysis certifies @only as the only possible callee -- and is
        # wrong about the object main actually passes. The guard is what
        # makes that survivable: control takes the preserved indirect edge
        # and the real callee runs.
        body = r"""
%struct.ops = type { ptr, ptr, i64 }
%struct.other = type { ptr, ptr, i64 }
declare i32 @printf(ptr, ...)
@fmt = private constant [9 x i8] c"%d=%lld\0A\00"
define i64 @only(i64 %x) { %r = mul i64 %x, 10 ret i64 %r }
define i64 @impostor(i64 %x) { %r = add i64 %x, 7 ret i64 %r }
@inst = global %struct.ops { ptr @only, ptr null, i64 0 }
@other = global %struct.other { ptr @impostor, ptr null, i64 0 }
define i64 @dispatch(ptr %o, i64 %v) {
entry:
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r = call i64 %f(i64 %v)
  %t = add i64 %r, 1
  ret i64 %t
}
define i32 @main() {
  %a = call i64 @dispatch(ptr @inst, i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i32 1, i64 %a)
  %b = call i64 @dispatch(ptr @other, i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i32 2, i64 %b)
  ret i32 0
}
"""
        count, text = self.rewrite(body)
        self.assertEqual(count, 1)
        self.assertIn('icmp eq ptr %f, @only', text)
        before = subprocess.run(['lli-18', str(self.path / 'module.ll')],
                                capture_output=True, text=True)
        after = subprocess.run(['lli-18', str(self.path / 'module.out.ll')],
                               capture_output=True, text=True)
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        # 1=51 takes the guarded direct arm; 2=13 is the certified target
        # being wrong and the indirect arm carrying the real callee.
        self.assertEqual(before.stdout, '1=51\n2=13\n')
        self.assertEqual(after.stdout, before.stdout)

    def test_a_site_with_an_escaped_candidate_is_left_alone(self):
        count, text = self.rewrite(OPS + '''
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
        self.assertEqual(count, 0)
        self.assertNotIn('ebpfos.is.target', text)

    def test_two_possible_targets_are_left_alone(self):
        count, _ = self.rewrite(OPS + '''
define void @first() { ret void }
define void @second() { ret void }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @first, ptr %s
  store ptr @second, ptr %s
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(count, 0)

    def test_a_declaration_only_target_is_left_alone(self):
        count, _ = self.rewrite(OPS + '''
declare void @external()
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @external, ptr %s
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  call void %f()
  ret void
}
''')
        self.assertEqual(count, 0)

    def test_musttail_is_left_alone_but_tail_is_carried(self):
        # `tail` is a hint about the callee's use of the caller frame and
        # stays true of the same callee reached directly. `musttail` demands
        # the call be immediately followed by a return, which the guard
        # diamond breaks.
        must, _ = self.rewrite(OPS + '''
define void @only(ptr %x) { ret void }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @only, ptr %s
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  musttail call void %f(ptr %o)
  ret void
}
''')
        self.assertEqual(must, 0)
        plain, text = self.rewrite(OPS + '''
define void @only() { ret void }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @only, ptr %s
  ret void
}
define void @dispatch(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  tail call void %f()
  ret void
}
''')
        self.assertEqual(plain, 1)
        self.assertIn('tail call void @only()', text)

    def test_a_successor_phi_follows_the_split(self):
        # Splitting the block moves its terminator, so a phi in a successor
        # names a predecessor that no longer reaches it. The driver verifies
        # the module, so a stale edge fails this outright.
        count, text = self.rewrite(OPS + '''
define i64 @only(i64 %x) { ret i64 %x }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @only, ptr %s
  ret void
}
define i64 @dispatch(ptr %o, i64 %v, i1 %c) {
entry:
  br i1 %c, label %call, label %other
call:
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r = call i64 %f(i64 %v)
  br label %exit
other:
  br label %exit
exit:
  %m = phi i64 [ %r, %call ], [ 0, %other ]
  ret i64 %m
}
''')
        self.assertEqual(count, 1)
        self.assertIn('%ebpfos.join', text.split('exit:')[1])
        self.assertNotIn('[ %r, %call ]', text)

    def test_call_site_attributes_reach_the_specialized_call(self):
        count, text = self.rewrite(OPS + '''
define i64 @only(ptr %p) { ret i64 0 }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @only, ptr %s
  ret void
}
define i64 @dispatch(ptr %o, ptr %p) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r = call i64 %f(ptr noundef nonnull %p)
  ret i64 %r
}
''')
        self.assertEqual(count, 1)
        self.assertIn('call i64 @only(ptr noundef nonnull %p)', text)


    def test_recorded_ordinals_locate_the_rewritten_instructions(self):
        # The sidecar ships beside the *transformed* module, so a coordinate
        # taken before the rewrite points at the wrong instruction. These are
        # re-derived by walking the written module.
        count, _ = self.rewrite(self.SINGLETON)
        self.assertEqual(count, 1)
        guard = self.located[('dispatch', 3, 0)]
        direct = self.located[('dispatch', 3, 1)]
        indirect = self.located[('dispatch', 3, 2)]
        self.assertIn('icmp eq ptr', guard)
        self.assertIn('call i64 @only', direct)
        self.assertIn('call i64 %f', indirect)

    def test_two_rewrites_in_one_function_both_locate_correctly(self):
        # Two certified sites in one function, where the second rewrite
        # splits a block the first one created. Both records must still name
        # real positions. (Measured: appending the new blocks past the
        # recorded ones means the first site's instructions do not actually
        # move, so this does not distinguish per-site from post-pass
        # coordinates -- it pins that multiple rewrites compose.)
        count, _ = self.rewrite(OPS + '''
define i64 @only(i64 %x) { ret i64 %x }
define void @install(ptr %o) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  store ptr @only, ptr %s
  ret void
}
define i64 @two(ptr %o, i64 %v, i1 %c) {
entry:
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r1 = call i64 %f(i64 %v)
  %r2 = call i64 %f(i64 %r1)
  br i1 %c, label %left, label %right
left:
  br label %exit
right:
  br label %exit
exit:
  %m = phi i64 [ %r2, %left ], [ 0, %right ]
  ret i64 %m
}
''')
        self.assertEqual(count, 2)
        for source_ordinal in (3, 4):
            self.assertIn('icmp eq ptr',
                          self.located[('two', source_ordinal, 0)])
            self.assertIn('call i64 @only',
                          self.located[('two', source_ordinal, 1)])
            self.assertIn('call i64 %f',
                          self.located[('two', source_ordinal, 2)])


class ClosedWorldDispatchTests(unittest.TestCase):
    """Turning indirect calls into calls the BPF verifier will accept.

    BPF has no verifiable indirect call: `callx` is BPF_JMP|BPF_CALL|BPF_X
    and the verifier rejects any BPF_CALL whose source is not BPF_K. So an
    indirect call is an execution blocker, and guarding one site only adds a
    verifiable path beside the unverifiable one.

    The lowering needs no trust in the target-set analysis. A value that can
    legally be called is the address of a function, and a function address
    only enters the program as a function constant, so the address-taken
    functions of a signature exhaustively enumerate what a call of that type
    can reach. Comparing against each and calling it directly is therefore
    semantics preserving by construction. A signature whose address-taken
    set includes a declaration is not enumerable -- there is no body to call
    -- and is left alone rather than given a terminator that would be a lie.
    """

    DRIVER = r'''#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef c = LLVMContextCreate();
  LLVMMemoryBufferRef b = nullptr; LLVMModuleRef m = nullptr; char *e = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &e)) return 2;
  if (LLVMParseIRInContext(c, b, &m, &e)) { std::cerr << (e ? e : "parse") << "\n"; return 2; }
  auto sites = discover_indirect_call_targets(m);
  auto dispatch = lower_indirect_calls_to_closed_dispatch(m, sites);
  char *err = nullptr;
  if (LLVMVerifyModule(m, 2, &err)) { std::cerr << (err ? err : "invalid") << "\n"; return 4; }
  unsigned rewritten = 0, arms = 0;
  for (auto &d : dispatch) { rewritten += d.rewritten_sites; arms += d.arms; }
  std::cerr << "dispatchers=" << dispatch.size() << " rewritten=" << rewritten
            << " arms=" << arms << "\n";
  LLVMPrintModuleToFile(m, argv[2], &err);
  return 0;
}
'''

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        driver = cls.path / 'driver.cpp'
        driver.write_text(cls.DRIVER)
        cls.binary = cls.path / 'driver'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++-18', '-std=c++17', '-I', str(PASS.parent),
                        str(driver), *flags, '-l:libLLVM.so.18.1', '-O1',
                        '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def lower(self, body):
        source = self.path / 'module.ll'
        source.write_text(PRELUDE + body)
        output = self.path / 'module.out.ll'
        done = subprocess.run([str(self.binary), str(source), str(output)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        report = done.stderr.split('dispatchers=')[1].split()
        return ({'dispatchers': int(report[0]),
                 'rewritten': int(report[1].split('=')[1]),
                 'arms': int(report[2].split('=')[1])},
                output.read_text())

    THREE = r'''
%struct.ops = type { ptr, i64 }
declare i32 @printf(ptr, ...)
@fmt = private constant [9 x i8] c"%d=%lld\0A\00"
define i64 @alpha(i64 %x) { %r = mul i64 %x, 10 ret i64 %r }
define i64 @beta(i64 %x)  { %r = add i64 %x, 7  ret i64 %r }
define i64 @gamma(i64 %x) { %r = sub i64 %x, 3  ret i64 %r }
@a = internal constant %struct.ops { ptr @alpha, i64 0 }
@b = internal constant %struct.ops { ptr @beta,  i64 0 }
@g = internal constant %struct.ops { ptr @gamma, i64 0 }
define i64 @call_a(i64 %v) {
  %f = load ptr, ptr @a
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
define i64 @call_b(i64 %v) {
  %f = load ptr, ptr @b
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
define i64 @call_g(i64 %v) {
  %f = load ptr, ptr @g
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
define i32 @main() {
  %x = call i64 @call_a(i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i32 1, i64 %x)
  %y = call i64 @call_b(i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i32 2, i64 %y)
  %z = call i64 @call_g(i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i32 3, i64 %z)
  ret i32 0
}
'''

    def test_every_real_callee_still_runs(self):
        counts, _ = self.lower(self.THREE)
        self.assertEqual(counts['dispatchers'], 1)
        self.assertEqual(counts['rewritten'], 3)
        self.assertEqual(counts['arms'], 3)
        before = subprocess.run(['lli-18', str(self.path / 'module.ll')],
                                capture_output=True, text=True)
        after = subprocess.run(['lli-18', str(self.path / 'module.out.ll')],
                               capture_output=True, text=True)
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(before.stdout, '1=50\n2=12\n3=2\n')
        self.assertEqual(after.stdout, before.stdout)

    def test_the_call_the_verifier_rejects_is_gone(self):
        # callx is what makes these sites unexecutable; the lowering has to
        # remove it, not merely add a direct path beside it.
        _, text = self.lower(self.THREE)
        body = text.split('define i64 @call_a')[1].split('\n}')[0]
        self.assertNotIn('call i64 %f', body)
        self.assertIn('@__ebpfos_indirect_dispatch_', body)

    def test_the_enumeration_covers_every_address_taken_function(self):
        _, text = self.lower(self.THREE)
        arms = text.split('@__ebpfos_indirect_dispatch_0(ptr %0, i64 %1)')[1]
        arms = arms.split('\n}')[0]
        for target in ('@alpha', '@beta', '@gamma'):
            self.assertIn('icmp eq ptr %0, ' + target, arms)
            self.assertIn('call i64 ' + target, arms)
        # The exhausted path is impossible for sealed storage. It still gets
        # a concrete return so the BPF backend does not encode an off-end jump.
        self.assertIn('ret i64 0', arms)
        self.assertNotIn('unreachable', arms)

    def test_a_signature_with_a_declaration_is_left_alone(self):
        counts, text = self.lower(r'''
%struct.ops = type { ptr, i64 }
declare i64 @external(i64)
define i64 @local(i64 %x) { ret i64 %x }
@a = internal constant %struct.ops { ptr @local, i64 0 }
@b = internal constant %struct.ops { ptr @external, i64 0 }
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @a
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 0)
        self.assertIn('call i64 %f', text)

    def test_musttail_is_left_alone(self):
        counts, _ = self.lower(r'''
%struct.ops = type { ptr, i64 }
define void @only(ptr %x) { ret void }
@a = internal constant %struct.ops { ptr @only, i64 0 }
define void @dispatch(ptr %o) {
  %f = load ptr, ptr @a
  musttail call void %f(ptr %o)
  ret void
}
''')
        self.assertEqual(counts['dispatchers'], 0)

    def test_argument_attributes_follow_the_shifted_slot(self):
        # The dispatcher takes the callee in slot zero, so every parameter
        # attribute moves one place. Getting this wrong puts nonnull on an
        # integer, which the IR verifier rejects outright.
        counts, text = self.lower(r'''
%struct.ops = type { ptr, i64 }
define i64 @only(ptr %p, i64 %n) { ret i64 %n }
@a = internal constant %struct.ops { ptr @only, i64 0 }
define i64 @dispatch(ptr %p) {
  %f = load ptr, ptr @a
  %r = call i64 %f(ptr noundef nonnull %p, i64 noundef 7)
  ret i64 %r
}
''')
        self.assertEqual(counts['rewritten'], 1)
        self.assertIn('ptr noundef nonnull %p', text)
        self.assertNotIn('i64 noundef nonnull', text)

    def test_one_dispatcher_serves_every_site_of_its_signature(self):
        counts, _ = self.lower(r'''
%struct.ops = type { ptr, i64 }
define i64 @alpha(i64 %x) { ret i64 %x }
define i64 @beta(i64 %x) { ret i64 %x }
@a = internal constant %struct.ops { ptr @alpha, i64 0 }
@b = internal constant %struct.ops { ptr @beta, i64 0 }
define i64 @one(i64 %v) {
  %f = load ptr, ptr @a
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
define i64 @two(i64 %v) {
  %f = load ptr, ptr @b
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        # Cost is per signature, not per site: each function has exactly one
        # type, so the arms do not multiply with call sites.
        self.assertEqual(counts['dispatchers'], 1)
        self.assertEqual(counts['rewritten'], 2)
        self.assertEqual(counts['arms'], 2)


    def test_a_declaration_already_called_directly_can_be_an_arm(self):
        # The blockers on the real image are static-call trampolines and asm
        # entry points. An arm for one is a direct call like any other, and
        # if the module already calls that symbol directly then naming it
        # here adds no link obligation that did not already exist.
        counts, text = self.lower(r'''
%struct.ops = type { ptr, i64 }
declare i64 @trampoline(i64)
define i64 @local(i64 %x) { ret i64 %x }
@a = internal constant %struct.ops { ptr @local, i64 0 }
@b = internal constant %struct.ops { ptr @trampoline, i64 0 }
define i64 @also_calls_it(i64 %v) {
  %r = call i64 @trampoline(i64 %v)
  ret i64 %r
}
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @b
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 1)
        self.assertEqual(counts['arms'], 2)
        self.assertIn('call i64 @trampoline', text)
        self.assertNotIn('call i64 %f', text.split('@dispatch')[1])


    def test_an_externally_supplied_callback_is_left_alone(self):
        # The enumeration is only exhaustive if the callee cannot have come
        # from outside. Here it can: @run is public, and a second link unit
        # hands it a table holding a function whose constant never appears
        # in the module being transformed. Calling it is well defined, so a
        # dispatcher built from this module's functions would be a
        # miscompile -- it would miss the callee and fall into unreachable.
        unit_a = self.path / 'unit_a.ll'
        unit_a.write_text(PRELUDE + r'''
%struct.ops = type { ptr, i64 }
define i64 @local_cb(i64 %x) { %r = mul i64 %x, 10 ret i64 %r }
@local_table = internal constant %struct.ops { ptr @local_cb, i64 0 }
define i64 @run(ptr %o, i64 %v) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        unit_b = self.path / 'unit_b.ll'
        unit_b.write_text(PRELUDE + r'''
%struct.ops = type { ptr, i64 }
declare i32 @printf(ptr, ...)
declare i64 @run(ptr, i64)
@fmt = private constant [12 x i8] c"result=%lld\00"
define i64 @external_cb(i64 %x) { %r = add i64 %x, 1000 ret i64 %r }
@their_table = global %struct.ops { ptr @external_cb, i64 0 }
define i32 @main() {
  %r = call i64 @run(ptr @their_table, i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i64 %r)
  ret i32 0
}
''')
        lowered = self.path / 'unit_a.out.ll'
        done = subprocess.run(
            [str(self.binary), str(unit_a), str(lowered)],
            capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('dispatchers=0', done.stderr)
        # The site keeps its indirect call: unproved is left alone, not
        # aborted.
        self.assertIn('call i64 %f', lowered.read_text())

        def run_linked(first):
            linked = self.path / 'linked.ll'
            subprocess.run(['llvm-link-18', str(first), str(unit_b),
                            '-S', '-o', str(linked)], check=True,
                           capture_output=True)
            out = subprocess.run(['lli-18', str(linked)],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            return out.stdout

        self.assertEqual(run_linked(unit_a), 'result=1005')
        self.assertEqual(run_linked(lowered), 'result=1005')

    def test_a_mutable_table_nothing_writes_is_still_sealed(self):
        # Not every ops table is marked const. An internal one that the
        # module never writes and never lets escape still cannot change.
        counts, _ = self.lower(r'''
%struct.ops = type { ptr, i64 }
define i64 @only(i64 %x) { ret i64 %x }
@t = internal global %struct.ops { ptr @only, i64 0 }
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @t
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 1)

    def test_a_table_the_module_writes_is_not_sealed(self):
        counts, text = self.lower(r'''
%struct.ops = type { ptr, i64 }
define i64 @only(i64 %x) { ret i64 %x }
define i64 @other(i64 %x) { ret i64 %x }
@t = internal global %struct.ops { ptr @only, i64 0 }
define void @install() {
  store ptr @other, ptr @t
  ret void
}
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @t
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 0)
        self.assertIn('call i64 %f', text)

    def test_a_table_another_unit_can_name_is_not_sealed(self):
        # External linkage: some other object can write it.
        counts, text = self.lower(r'''
%struct.ops = type { ptr, i64 }
define i64 @only(i64 %x) { ret i64 %x }
@t = global %struct.ops { ptr @only, i64 0 }
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @t
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 0)
        self.assertIn('call i64 %f', text)

    def test_a_table_whose_address_escapes_is_not_sealed(self):
        # Internal and never written here, but a pointer to it is handed
        # out, so something else can write through it.
        counts, text = self.lower(r'''
%struct.ops = type { ptr, i64 }
declare void @hand_it_over(ptr)
define i64 @only(i64 %x) { ret i64 %x }
@t = internal global %struct.ops { ptr @only, i64 0 }
define void @leak() {
  call void @hand_it_over(ptr @t)
  ret void
}
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @t
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 0)
        self.assertIn('call i64 %f', text)

    def test_a_constant_table_tolerates_an_escaping_address(self):
        # A constant cannot be written even through an escaped pointer.
        counts, _ = self.lower(r'''
%struct.ops = type { ptr, i64 }
declare void @hand_it_over(ptr)
define i64 @only(i64 %x) { ret i64 %x }
@t = internal constant %struct.ops { ptr @only, i64 0 }
define void @share() {
  call void @hand_it_over(ptr @t)
  ret void
}
define i64 @dispatch(i64 %v) {
  %f = load ptr, ptr @t
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['dispatchers'], 1)


class TypedIndirectPortalTests(unittest.TestCase):
    """Concentrating the call the verifier rejects instead of scattering it.

    Enumeration only removes an indirect call where the callee provably came
    from storage this module controls, which on the real image is almost
    nowhere. Those calls stay indirect. What can still be done is route
    every site of a signature through one portal that performs the single
    remaining indirect call, so the program holds one `callx` per signature
    rather than one per site.

    This is not a claim that the program verifies. It is the same calls to
    the same callees; nothing is dropped, substituted or special-cased.
    """

    DRIVER = r'''#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef c = LLVMContextCreate();
  LLVMMemoryBufferRef b = nullptr; LLVMModuleRef m = nullptr; char *e = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &e)) return 2;
  if (LLVMParseIRInContext(c, b, &m, &e)) { std::cerr << (e ? e : "parse") << "\n"; return 2; }
  auto sites = discover_indirect_call_targets(m);
  auto portals = route_indirect_calls_through_typed_portals(m, sites);
  char *err = nullptr;
  if (LLVMVerifyModule(m, 2, &err)) { std::cerr << (err ? err : "invalid") << "\n"; return 4; }
  unsigned rewritten = 0;
  for (auto &p : portals) rewritten += p.rewritten_sites;
  std::cerr << "portals=" << portals.size() << " rewritten=" << rewritten << "\n";
  // Deepest direct-call chain from argv[3], if given. A portal inserts one
  // frame on any path that goes through it, which counts against the BPF
  // call-frame budget.
  if (argc > 3) {
    LLVMValueRef root = LLVMGetNamedFunction(m, argv[3]);
    std::map<LLVMValueRef,int> best; std::set<LLVMValueRef> onstack;
    std::function<int(LLVMValueRef)> depth = [&](LLVMValueRef f)->int{
      if (best.count(f)) return best[f];
      if (onstack.count(f)) return 0;
      onstack.insert(f);
      int d = 0;
      for (LLVMBasicBlockRef bb=LLVMGetFirstBasicBlock(f); bb; bb=LLVMGetNextBasicBlock(bb))
        for (LLVMValueRef i=LLVMGetFirstInstruction(bb); i; i=LLVMGetNextInstruction(i)) {
          if (!LLVMIsACallInst(i) || debug_intrinsic_call(i)) continue;
          LLVMValueRef cal = LLVMGetCalledValue(i);
          if (cal && LLVMIsAFunction(cal) && LLVMGetFirstBasicBlock(cal))
            d = std::max(d, depth(cal));
        }
      onstack.erase(f); best[f] = d + 1; return d + 1;
    };
    std::cerr << "depth=" << (root && LLVMGetFirstBasicBlock(root) ? depth(root) : 0) << "\n";
  }
  LLVMPrintModuleToFile(m, argv[2], &err);
  return 0;
}
'''

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        driver = cls.path / 'driver.cpp'
        driver.write_text(cls.DRIVER)
        cls.binary = cls.path / 'driver'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++-18', '-std=c++17', '-I', str(PASS.parent),
                        str(driver), *flags, '-l:libLLVM.so.18.1', '-O1',
                        '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def route(self, body, name='module', depth_root=None):
        source = self.path / (name + '.ll')
        source.write_text(PRELUDE + body)
        output = self.path / (name + '.out.ll')
        command = [str(self.binary), str(source), str(output)]
        if depth_root:
            command.append(depth_root)
        done = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        report = done.stderr.split('portals=')[1].split()
        counts = {'portals': int(report[0]),
                  'rewritten': int(report[1].split('=')[1])}
        if 'depth=' in done.stderr:
            counts['depth'] = int(done.stderr.split('depth=')[1].split()[0])
        return (counts, output.read_text(), source, output)

    CALLER_SUPPLIED = r'''
%struct.ops = type { ptr, i64 }
define i64 @local_cb(i64 %x) { %r = mul i64 %x, 10 ret i64 %r }
@local_table = internal constant %struct.ops { ptr @local_cb, i64 0 }
define i64 @run(ptr %o, i64 %v) {
  %s = getelementptr inbounds %struct.ops, ptr %o, i32 0, i32 0
  %f = load ptr, ptr %s
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
'''

    def test_a_callee_from_another_unit_still_runs(self):
        # The case that broke enumeration. Routing must not care where the
        # callee came from, because it does not enumerate anything.
        counts, text, source, output = self.route(self.CALLER_SUPPLIED)
        self.assertEqual(counts['portals'], 1)
        self.assertEqual(counts['rewritten'], 1)
        other = self.path / 'other.ll'
        other.write_text(PRELUDE + r'''
%struct.ops = type { ptr, i64 }
declare i32 @printf(ptr, ...)
declare i64 @run(ptr, i64)
@fmt = private constant [12 x i8] c"result=%lld\00"
define i64 @external_cb(i64 %x) { %r = add i64 %x, 1000 ret i64 %r }
@their_table = global %struct.ops { ptr @external_cb, i64 0 }
define i32 @main() {
  %r = call i64 @run(ptr @their_table, i64 5)
  call i32 (ptr, ...) @printf(ptr @fmt, i64 %r)
  ret i32 0
}
''')

        def run_linked(first):
            linked = self.path / 'linked.ll'
            subprocess.run(['llvm-link-18', str(first), str(other),
                            '-S', '-o', str(linked)], check=True,
                           capture_output=True)
            out = subprocess.run(['lli-18', str(linked)],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            return out.stdout

        self.assertEqual(run_linked(source), 'result=1005')
        self.assertEqual(run_linked(output), 'result=1005')

    def test_the_indirect_call_survives_exactly_once(self):
        _, text, _, _ = self.route(self.CALLER_SUPPLIED)
        # gone from the site
        site = text.split('define i64 @run')[1].split('\n}')[0]
        self.assertNotIn('call i64 %f', site)
        self.assertIn('@__ebpfos_indirect_portal_', site)
        # and present once, in the portal
        self.assertEqual(text.count('call i64 %0('), 1)

    def test_the_portal_is_not_inlined_back(self):
        # Without noinline the BPF backend folds the portal into every site
        # at -O2 and the indirect call is scattered again; that was measured
        # on real output, not assumed.
        _, text, _, _ = self.route(self.CALLER_SUPPLIED)
        header = [line for line in text.splitlines()
                  if line.startswith('define internal')
                  and '@__ebpfos_indirect_portal_' in line][0]
        group = header.rsplit('#', 1)[1].split()[0]
        self.assertIn('noinline',
                      [line for line in text.splitlines()
                       if line.startswith('attributes #' + group + ' =')][0])

    def test_one_portal_serves_every_site_of_its_signature(self):
        counts, _, _, _ = self.route(r'''
%struct.ops = type { ptr, i64 }
define i64 @a(ptr %o, i64 %v) {
  %f = load ptr, ptr %o
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
define i64 @b(ptr %o, i64 %v) {
  %f = load ptr, ptr %o
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
define i64 @c(ptr %o, i64 %v) {
  %f = load ptr, ptr %o
  %r = call i64 %f(i64 %v)
  ret i64 %r
}
''')
        self.assertEqual(counts['portals'], 1)
        self.assertEqual(counts['rewritten'], 3)

    def test_a_variadic_signature_is_left_alone(self):
        # A portal cannot forward a variadic argument list.
        counts, text, _, _ = self.route(r'''
define i32 @dispatch(ptr %f, i32 %a) {
  %r = call i32 (i32, ...) %f(i32 %a, i32 7)
  ret i32 %r
}
''')
        self.assertEqual(counts['portals'], 0)
        self.assertIn('call i32 (i32, ...) %f', text)

    def test_musttail_is_left_alone(self):
        counts, _, _, _ = self.route(r'''
define void @dispatch(ptr %f) {
  musttail call void %f(ptr %f)
  ret void
}
''')
        self.assertEqual(counts['portals'], 0)

    def test_argument_attributes_follow_the_shifted_slot(self):
        counts, text, _, _ = self.route(r'''
define i64 @dispatch(ptr %f, ptr %p) {
  %r = call i64 %f(ptr noundef nonnull %p, i64 noundef 7)
  ret i64 %r
}
''')
        self.assertEqual(counts['rewritten'], 1)
        self.assertIn('ptr noundef nonnull %p', text)
        self.assertNotIn('i64 noundef nonnull', text)


    def test_a_signature_that_fills_the_argument_registers_is_not_routed(self):
        # BPF passes arguments in r1-r5 with no stack argument area. The
        # portal spends one register on the callee, so a five-argument
        # signature would need six and the backend rejects it outright with
        # "stack arguments are not supported". Such a site keeps its
        # indirect call.
        counts, text, _, _ = self.route(r'''
define i64 @five(ptr %f, i64 %a, i64 %b, i64 %c, i64 %d, i64 %e) {
  %r = call i64 %f(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e)
  ret i64 %r
}
''', 'five')
        self.assertEqual(counts['portals'], 0)
        self.assertIn('call i64 %f(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e)',
                      text)

    def test_a_signature_that_leaves_one_register_free_is_routed(self):
        counts, _, _, _ = self.route(r'''
define i64 @four(ptr %f, i64 %a, i64 %b, i64 %c, i64 %d) {
  %r = call i64 %f(i64 %a, i64 %b, i64 %c, i64 %d)
  ret i64 %r
}
''', 'four')
        self.assertEqual(counts['portals'], 1)

    def test_an_aggregate_argument_is_counted_in_registers(self):
        # A by-value aggregate can occupy more than one register, so the
        # budget has to be counted in registers rather than parameters.
        # {i64, i64, i64, i64} is four registers; with the callee that is
        # five, leaving no room for the trailing i64.
        counts, _, _, _ = self.route(r'''
%struct.quad = type { i64, i64, i64, i64 }
define i64 @wide(ptr %f, %struct.quad %q, i64 %t) {
  %r = call i64 %f(%struct.quad %q, i64 %t)
  ret i64 %r
}
''', 'wide')
        self.assertEqual(counts['portals'], 0)

    def test_every_generated_portal_compiles_for_bpf(self):
        # The backend is the authority here, so run it. Before the register
        # rule this emitted "stack arguments are not supported" and
        # "too many arguments".
        # The callee comes from a global so the site functions themselves
        # stay inside the register budget; otherwise the fixture would be
        # unbuildable for reasons that have nothing to do with portals.
        bodies = ['@slot = internal global ptr null']
        for count in range(0, 6):
            params = ', '.join('i64 %%a%d' % i for i in range(count))
            bodies.append(
                'define i64 @site%d(%s) {\n'
                '  %%f = load ptr, ptr @slot\n'
                '  %%r = call i64 %%f(%s)\n'
                '  ret i64 %%r\n}' % (count, params, params))
        _, text, _, output = self.route('\n'.join(bodies), 'arity')
        stripped = self.path / 'arity.bpf.ll'
        stripped.write_text(
            '\n'.join(line for line in text.splitlines()
                       if not line.startswith('target datalayout')
                       and not line.startswith('target triple')))
        done = subprocess.run(
            ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-c',
             str(stripped), '-o', str(self.path / 'arity.o')],
            capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn('too many arguments', done.stderr)
        self.assertNotIn('stack arguments are not supported', done.stderr)

    def test_a_portal_costs_exactly_one_frame_on_its_path(self):
        # The portal is a real call, so a path through it is one frame
        # deeper. That counts against the BPF budget of 8 and is the honest
        # cost of concentrating the indirect call.
        body = r'''
define void @leaf() { ret void }
define void @mid(ptr %f) {
  call void %f()
  ret void
}
define void @top(ptr %f) {
  call void @mid(ptr %f)
  ret void
}
'''
        counts, _, source, _ = self.route(body, 'depth', depth_root='top')
        self.assertEqual(counts['portals'], 1)
        # top -> mid -> portal is three frames; without the portal it is two.
        self.assertEqual(counts['depth'], 3)

    def test_routing_leaves_a_portal_free_path_alone(self):
        # A chain with no indirect call must not get deeper just because
        # portals exist elsewhere in the module.
        body = r'''
define void @leaf() { ret void }
define void @a() { call void @leaf() ret void }
define void @b() { call void @a() ret void }
define void @elsewhere(ptr %f) {
  call void %f()
  ret void
}
'''
        counts, _, _, _ = self.route(body, 'nodepth', depth_root='b')
        self.assertEqual(counts['portals'], 1)
        self.assertEqual(counts['depth'], 3)


class DeepCallBoundaryPlanTests(unittest.TestCase):
    """Where the frame budget forces a boundary.

    BPF allows eight nested BPF-to-BPF frames. On the canonical source image
    the longest chain from the syscall entries the declared busybox workloads
    need is 105, and it stays 105 even when all 942 bpf-to-native portal
    targets are treated as boundaries, because the deep chain does not pass
    through any of them.

    Nothing in this pass can close that. Inlining is the only frame-removing
    transform available here and on that chain only 32 of the 105 callees have
    a single caller. The rest need a real boundary, which is the portal
    substrate's step. This computes where those boundaries have to go; it
    deliberately does not rewrite or drop a call to make the number smaller.
    """

    DRIVER = r'''#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc, char **argv) {
  LLVMContextRef c = LLVMContextCreate();
  LLVMMemoryBufferRef b = nullptr; LLVMModuleRef m = nullptr; char *e = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &e)) return 2;
  if (LLVMParseIRInContext(c, b, &m, &e)) { std::cerr << (e ? e : "parse") << "\n"; return 2; }
  unsigned budget = (unsigned)std::atoi(argv[2]);
  std::vector<std::string> roots;
  for (int i = 3; i < argc; ++i) roots.push_back(argv[i]);
  unsigned before = 0, after = 0;
  auto plan = plan_deep_call_boundaries(m, roots, budget, before, after);
  std::ostringstream out;
  emit_deep_call_boundary_plan(out, plan, budget, before, after);
  std::string body = out.str();
  std::cout << "{" << body.substr(0, body.rfind(',')) << "}";
  std::cerr << "before=" << before << " after=" << after
            << " cuts=" << plan.size() << "\n";
  return 0;
}
'''

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        driver = cls.path / 'driver.cpp'
        driver.write_text(cls.DRIVER)
        cls.binary = cls.path / 'driver'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++-18', '-std=c++17', '-I', str(PASS.parent),
                        str(driver), *flags, '-l:libLLVM.so.18.1', '-O1',
                        '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def plan(self, body, budget, *roots):
        source = self.path / 'module.ll'
        source.write_text(PRELUDE + body)
        done = subprocess.run(
            [str(self.binary), str(source), str(budget), *roots],
            capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        report = done.stderr.split()
        summary = {item.split('=')[0]: int(item.split('=')[1])
                   for item in report if '=' in item}
        return summary, json.loads(done.stdout)['deep_call_boundary_plan']

    def chain(self, length):
        body = ['define void @leaf() { ret void }']
        previous = 'leaf'
        for index in range(length):
            name = 'f%d' % index
            body.append('define void @%s() { call void @%s() ret void }'
                        % (name, previous))
            previous = name
        return '\n'.join(body), previous

    def test_a_chain_within_budget_needs_no_boundary(self):
        body, root = self.chain(3)
        summary, plan = self.plan(body, 8, root)
        self.assertEqual(summary['before'], 4)
        self.assertEqual(plan, [])

    def test_a_chain_over_budget_is_cut_until_it_fits(self):
        body, root = self.chain(30)
        summary, plan = self.plan(body, 8, root)
        self.assertEqual(summary['before'], 31)
        self.assertLessEqual(summary['after'], 8)
        self.assertTrue(plan)
        # Every cut names a real function in the chain, chosen by depth and
        # never by name.
        for record in plan:
            self.assertRegex(record['boundary_function'], r'^(f\d+|leaf)$')
            self.assertEqual(record['frame_budget'], 8)
            self.assertEqual(record['depth_before'], 31)
            self.assertEqual(record['relation_kind'],
                             'deep-call-boundary-plan')
            self.assertEqual(record['selection'],
                             'computed-deepest-chain-cut')
            # It is a plan: the pass must not rewrite the IR to fake depth.
            self.assertEqual(record['transform'],
                             'authentication-only-no-ir-rewrite')

    def test_an_existing_boundary_is_not_cut_again(self):
        body, root = self.chain(30)
        summary, plan = self.plan(body, 8, root)
        names = [record['boundary_function'] for record in plan]
        self.assertEqual(len(names), len(set(names)))

    def test_recursion_does_not_make_the_chain_unbounded(self):
        summary, _ = self.plan(r'''
define void @self() { call void @self() ret void }
define void @root() { call void @self() ret void }
''', 8, 'root')
        # A cycle is counted once rather than treated as infinite depth.
        self.assertLessEqual(summary['before'], 8)

    def test_an_external_callee_costs_no_frame(self):
        # Only BPF-to-BPF calls nest a frame; a call out of the program does
        # not, so a chain of external calls needs no boundary.
        summary, plan = self.plan(r'''
declare void @outside()
define void @root() { call void @outside() ret void }
''', 8, 'root')
        self.assertEqual(summary['before'], 1)
        self.assertEqual(plan, [])

    def test_the_budget_is_respected_rather_than_raised(self):
        body, root = self.chain(30)
        for budget in (4, 8, 16):
            summary, _ = self.plan(body, budget, root)
            self.assertLessEqual(summary['after'], budget)


if __name__ == '__main__':
    unittest.main()
