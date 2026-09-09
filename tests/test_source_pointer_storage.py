"""Exercise the production LLVM storage-closure analysis against real parsed IR."""
from pathlib import Path
import ctypes
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class SourcePointerStorageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        source = cls.path / 'check.cpp'
        source.write_text('''#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
#include "source_pointer_storage.inc"
int main(int argc, char **argv) {
  LLVMContextRef c=LLVMContextCreate(); LLVMMemoryBufferRef b=nullptr;
  LLVMModuleRef m=nullptr; char *e=nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &e) || LLVMParseIRInContext(c,b,&m,&e)) return 2;
  if (std::string(argv[2]) == "all" && argc == 4) {
    unsigned count=lower_source_pointer_storage(c,m);
    if (LLVMPrintModuleToFile(m,argv[3],&e)) return 3;
    std::cout << count << "\\n"; return 0;
  }
  SourceStoredPointer r;
  bool ok=discover_source_pointer_storage(m,LLVMGetNamedGlobal(m,"slot"),std::stoull(argv[2]),r);
  if (argc == 4 && ok) {
    materialize_source_pointer_storage(c,r);
    if (LLVMPrintModuleToFile(m,argv[3],&e)) return 3;
  }
  std::cout << ok << " " << r.origins.size() << " " << r.loads.size() << "\\n";
}
''')
        cls.binary = cls.path / 'check'
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++', '-std=c++17', '-I', str(ROOT / 'tools/component-gen'),
                        str(source), *flags, '-l:libLLVM.so.18.1', '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, body, declaration='@slot = internal global ptr @a', offset=0):
        path = self.path / 'input.ll'
        path.write_text('target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"\n'
                        '@a = internal global i64 11\n@b = internal global i64 29\n' + declaration + '\n' + body)
        return tuple(map(int, subprocess.check_output([str(self.binary), str(path), str(offset)], text=True).split()))

    def test_dynamic_selected_store_keeps_both_live_origins(self):
        self.assertEqual(self.check('''define i64 @run(i1 %choose) {
 %p = select i1 %choose, ptr @a, ptr @b
 store ptr %p, ptr @slot
 %live = load volatile ptr, ptr @slot
 %value = load i64, ptr %live
 ret i64 %value
}'''), (1, 2, 1))

    def test_live_lowering_executes_both_runtime_choices(self):
        self.test_dynamic_selected_store_keeps_both_live_origins()
        output = self.path / 'lowered.ll'
        subprocess.run([str(self.binary), str(self.path / 'input.ll'), 'all', str(output)], check=True, capture_output=True)
        ir = output.read_text()
        self.assertIn('load volatile ptr, ptr @slot', ir)
        self.assertIn('ebpfos.storage.live.identity', ir)
        subprocess.run(['opt', '-passes=verify', '-disable-output', str(output)], check=True)
        library = self.path / 'live.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(output), '-o', str(library)], check=True, capture_output=True)
        run = ctypes.CDLL(str(library)).run
        run.argtypes = [ctypes.c_bool]
        run.restype = ctypes.c_uint64
        self.assertEqual([run(True), run(False), run(True)], [11, 29, 11])

    def test_partial_overlapping_write_rejected(self):
        self.assertEqual(self.check('''define void @run() {
 %p = getelementptr i8, ptr @slot, i64 4
 store i32 0, ptr %p
 ret void
}''')[0], 0)

    def test_shared_read_wrapper_preserves_live_slots_and_volatile_load(self):
        body = '''@other = internal global ptr @b
define internal ptr @read_slot(ptr %address) noinline {
 %value = load volatile ptr, ptr %address, align 8
 ret ptr %value
}
define i64 @run(i1 %choose) {
 %p = select i1 %choose, ptr @a, ptr @b
 store ptr %p, ptr @slot
 store ptr @b, ptr @other
 %live = call ptr @read_slot(ptr @slot)
 %second = call ptr @read_slot(ptr @other)
 %x = load i64, ptr %live
 %y = load i64, ptr %second
 %sum = add i64 %x, %y
 ret i64 %sum
}'''
        self.assertEqual(self.check(body), (1, 2, 1))
        output = self.path / 'wrapped.ll'
        subprocess.run([str(self.binary), str(self.path / 'input.ll'), 'all', str(output)],
                       check=True, capture_output=True)
        ir = output.read_text()
        self.assertIn('load volatile ptr, ptr %address, align 8', ir)
        self.assertIn('call ptr @read_slot(ptr @slot)', ir)
        self.assertIn('call ptr @read_slot(ptr @other)', ir)
        self.assertIn('ebpfos.storage.live.identity', ir)
        subprocess.run(['opt', '-passes=verify', '-disable-output', str(output)], check=True)
        library = self.path / 'wrapped.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(output), '-o', str(library)],
                       check=True, capture_output=True)
        run = ctypes.CDLL(str(library)).run
        run.argtypes = [ctypes.c_bool]
        run.restype = ctypes.c_uint64
        self.assertEqual([run(True), run(False), run(True)], [40, 58, 40])

    def test_read_wrapper_does_not_hide_writes_or_replace_return(self):
        for helper in ('''store ptr @b, ptr %address
 %value = load ptr, ptr %address
 ret ptr %value''', '''%value = load ptr, ptr %address
 ret ptr @a'''):
            with self.subTest(helper=helper):
                self.assertEqual(self.check('''@other = internal global ptr @b
define internal ptr @read_slot(ptr %address) {
''' + helper + '''
}
define ptr @run() {
 store ptr @b, ptr @slot
 %live = call ptr @read_slot(ptr @slot)
 %other = call ptr @read_slot(ptr @other)
 ret ptr %live
}''')[0], 0)

    def test_read_wrapper_operand_bundle_is_not_body_only_effect(self):
        self.assertEqual(self.check('''define internal ptr @read_slot(ptr %address) {
 %value = load ptr, ptr %address
 ret ptr %value
}
define ptr @run() {
 store ptr @b, ptr @slot
 %live = call ptr @read_slot(ptr @slot) [ "deopt"(ptr @slot) ]
 ret ptr %live
}''')[0], 0)

    def test_external_escape_rejected(self):
        self.assertEqual(self.check('''declare void @unknown(ptr)
define void @run() { call void @unknown(ptr @slot)
 ret void
}''')[0], 0)

    def test_struct_offset_uses_layout_and_ignores_disjoint_write(self):
        self.assertEqual(self.check('''define ptr @run() {
 %x = getelementptr {i32, ptr}, ptr @slot, i64 0, i32 0
 store i32 5, ptr %x
 %p = getelementptr {i32, ptr}, ptr @slot, i64 0, i32 1
 store ptr @b, ptr %p
 %v = load ptr, ptr %p
 ret ptr %v
}''', '@slot = internal global {i32, ptr} {i32 1, ptr @a}', 8), (1, 2, 1))

    def test_direct_internal_store_call(self):
        self.assertEqual(self.check('''define internal void @save(ptr %slot, ptr %value) {
 store ptr %value, ptr %slot
 ret void
}
define ptr @run(i1 %choose) {
 %p = select i1 %choose, ptr @a, ptr @b
 call void @save(ptr @slot, ptr %p)
 %v = load ptr, ptr @slot
 ret ptr %v
}'''), (1, 2, 1))

    def test_exact_pointer_copy(self):
        self.assertEqual(self.check('''@source = internal global ptr @b
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
define ptr @run() {
 store ptr @b, ptr @source
 call void @llvm.memcpy.p0.p0.i64(ptr @slot, ptr @source, i64 8, i1 false)
 %v = load ptr, ptr @slot
 ret ptr %v
}'''), (1, 2, 1))

    def test_allocator_without_lifetime_rejected(self):
        self.assertEqual(self.check('''declare noalias ptr @allocate(i64)
define void @run() {
 %p = call ptr @allocate(i64 8)
 store ptr %p, ptr @slot
 ret void
}''')[0], 0)

    def test_multiple_storage_actuals_are_not_conflated(self):
        self.assertEqual(self.check('''@other = internal global ptr @b
define internal ptr @read(ptr %slot) {
 %v = load ptr, ptr %slot
 ret ptr %v
}
define ptr @run() {
 %x = call ptr @read(ptr @other)
 %y = call ptr @read(ptr @slot)
 ret ptr %y
}'''), (1, 1, 1))

    def test_integer_pointer_store_rejected(self):
        self.assertEqual(self.check('''define void @run(i64 %bits) {
 %p = inttoptr i64 %bits to ptr
 store ptr %p, ptr @slot
 ret void
}''')[0], 0)

    def test_short_self_copy_is_not_treated_as_read_only(self):
        self.assertEqual(self.check('''declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
define void @run() {
 call void @llvm.memcpy.p0.p0.i64(ptr @slot, ptr @slot, i64 4, i1 false)
 ret void
}''')[0], 0)

    def test_external_initialization_rejected(self):
        self.assertEqual(self.check('''define void @run() {
 store ptr @b, ptr @slot
 ret void
}''', '@slot = internal externally_initialized global ptr @a')[0], 0)

    def test_module_assembly_rejected(self):
        self.assertEqual(self.check('module asm "nop"')[0], 0)

    def test_self_address_store_and_reloaded_alias_rejected(self):
        self.assertEqual(self.check('''define ptr @run(ptr %unknown) {
 store ptr @slot, ptr @slot
 %alias = load ptr, ptr @slot
 store ptr %unknown, ptr %alias
 %live = load ptr, ptr @slot
 ret ptr %live
}''')[0], 0)

    def test_function_inline_assembly_rejected(self):
        self.assertEqual(self.check('''define void @run() {
 call void asm sideeffect "nop", ""()
 ret void
}''')[0], 0)

    def lowered_count(self, body):
        self.check(body)
        output = self.path / 'dominance.ll'
        return int(subprocess.check_output([str(self.binary), str(self.path / 'input.ll'),
                                          'all', str(output)], text=True))

    def test_initial_read_without_store_not_materialized(self):
        self.assertEqual(self.lowered_count('''define ptr @read() {
 %live = load volatile ptr, ptr @slot
 ret ptr %live
}
define void @write() {
 store ptr @b, ptr @slot
 ret void
}'''), 0)

    def test_store_after_load_not_materialized(self):
        self.assertEqual(self.lowered_count('''define ptr @run() {
 %live = load volatile ptr, ptr @slot
 store ptr @b, ptr @slot
 ret ptr %live
}'''), 0)

    def test_unique_predecessor_store_materialized(self):
        self.assertEqual(self.lowered_count('''define ptr @run(i1 %choice) {
 %selected = select i1 %choice, ptr @a, ptr @b
 store ptr %selected, ptr @slot
 br label %next
next:
 %live = load volatile ptr, ptr @slot
 ret ptr %live
}'''), 1)

    def test_conditional_store_without_domination_not_materialized(self):
        self.assertEqual(self.lowered_count('''define ptr @run(i1 %choice) {
 br i1 %choice, label %write, label %read
write:
 store ptr @b, ptr @slot
 br label %read
read:
 %live = load volatile ptr, ptr @slot
 ret ptr %live
}'''), 0)

    def test_copy_from_unestablished_runtime_source_rejected(self):
        self.assertEqual(self.check('''@source = internal global ptr @b
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
define ptr @run() {
 call void @llvm.memcpy.p0.p0.i64(ptr @slot, ptr @source, i64 8, i1 false)
 %v = load ptr, ptr @slot
 ret ptr %v
}''')[0], 0)

    def test_external_slot_rejected(self):
        self.assertEqual(self.check('', '@slot = global ptr @a')[0], 0)

    def test_nested_pointer_array_executes_live_element_without_conflation(self):
        body = """define i64 @run(i1 %choose) {
 %dst = getelementptr [2 x [2 x ptr]], ptr @slot, i64 0, i64 1, i64 1
 %other = getelementptr [2 x [2 x ptr]], ptr @slot, i64 0, i64 0, i64 0
 %p = select i1 %choose, ptr @a, ptr @b
 store ptr @b, ptr %other
 store ptr %p, ptr %dst
 %live = load volatile ptr, ptr %dst
 %value = load i64, ptr %live
 ret i64 %value
}"""
        self.assertEqual(self.check(body, '@slot = internal global [2 x [2 x ptr]] zeroinitializer', 24), (1, 3, 1))
        output = self.path / 'array.ll'
        count = subprocess.check_output([str(self.binary), str(self.path / 'input.ll'), 'all', str(output)], text=True)
        self.assertEqual(int(count), 1)
        subprocess.run(['opt', '-passes=verify', '-disable-output', str(output)], check=True)
        library = self.path / 'array.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(output), '-o', str(library)], check=True, capture_output=True)
        run = ctypes.CDLL(str(library)).run
        run.argtypes = [ctypes.c_bool]
        run.restype = ctypes.c_uint64
        self.assertEqual([run(True), run(False), run(True)], [11, 29, 11])

    def test_array_of_structs_preserves_exact_initializer(self):
        self.assertEqual(self.check("""define ptr @run() {
 %p = getelementptr [2 x {i32, ptr}], ptr @slot, i64 0, i64 1, i32 1
 store ptr @a, ptr %p
 %v = load ptr, ptr %p
 ret ptr %v
}""", '@slot = internal global [2 x {i32, ptr}] [{i32, ptr} {i32 0, ptr @a}, {i32, ptr} {i32 7, ptr @b}]', 24), (1, 2, 1))

    def test_zero_struct_uses_typed_null(self):
        self.assertEqual(self.check("""define ptr @run() {
 %p = getelementptr {i32, ptr}, ptr @slot, i64 0, i32 1
 store ptr @a, ptr %p
 %v = load ptr, ptr %p
 ret ptr %v
}""", '@slot = internal global {i32, ptr} zeroinitializer', 8), (1, 2, 1))

    def test_array_rejects_partial_dynamic_and_unproved_allocator_writes(self):
        declaration = '@slot = internal global [2 x ptr] zeroinitializer'
        for operation in ("""%p = getelementptr i8, ptr @slot, i64 12
 store i32 1, ptr %p""", """%p = getelementptr [2 x ptr], ptr @slot, i64 0, i64 %index
 store ptr @a, ptr %p""", """%p = getelementptr [2 x ptr], ptr @slot, i64 0, i64 1
 %v = call ptr @allocate(i64 8)
 store ptr %v, ptr %p"""):
            with self.subTest(operation=operation):
                self.assertEqual(self.check('declare noalias ptr @allocate(i64)\ndefine void @run(i64 %index) {\n' + operation + '\n ret void\n}', declaration, 8)[0], 0)
        self.assertEqual(self.check('', declaration, 16)[0], 0)
        self.assertEqual(self.check('', declaration, 12)[0], 0)

if __name__ == '__main__':
    unittest.main()
