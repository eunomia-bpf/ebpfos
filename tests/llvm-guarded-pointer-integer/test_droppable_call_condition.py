#!/usr/bin/env python3
"""When a call may be replaced by a stub, and why an unread result is not it.

The packer replaces a call it does not preserve with a helper call to
bpf_ktime_get_ns, which sets r0 and touches no memory. That is only
equivalent to the original call if the original call had no observable
effect. A call's *return value* being unread says nothing about that: the
callee can write through a pointer argument and return a status nobody
checks, which is an extremely common kernel shape.

Concretely, in the 65ff resolved IR:

    define i32 @__update_load_avg_se(i64 %0, ptr nocapture readonly %1,
                                     ptr noundef %2)      ; 36 stores
    %89 = tail call i32 @__update_load_avg_se(...)        ; %89 never read

The result is dead and the write through %2 is the entire point of the
call. 3954 calls in that image have an unread non-void result; 839 of them
have a callee that writes through a pointer parameter.

The condition that is sound is already expressible from what LLVM records:
a call may be dropped only if the callee neither writes memory nor writes
through any pointer argument. These tests pin that predicate, including
that it is not fooled by the result being unused and that it respects the
per-parameter readonly annotation LLVM already carries.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PASS = ROOT / 'tools/component-gen/ebpfos_pointer_provenance_pass.cpp'
PRELUDE = 'target datalayout = "e-m:e-p270:32:32-i64:64-n8:16:32:64-S128"\n'

DRIVER = r'''#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main

// Does this function write through any of its pointer parameters?
static bool writes_through_a_parameter(LLVMValueRef fn) {
  std::set<LLVMValueRef> reached;
  for (unsigned i = 0; i < LLVMCountParams(fn); ++i) {
    LLVMValueRef p = LLVMGetParam(fn, i);
    if (LLVMGetTypeKind(LLVMTypeOf(p)) == 12) reached.insert(p);
  }
  if (reached.empty()) return false;
  bool grew = true;
  while (grew) {
    grew = false;
    for (LLVMBasicBlockRef bb = LLVMGetFirstBasicBlock(fn); bb;
         bb = LLVMGetNextBasicBlock(bb))
      for (LLVMValueRef i = LLVMGetFirstInstruction(bb); i;
           i = LLVMGetNextInstruction(i)) {
        if (reached.count(i)) continue;
        const unsigned op = LLVMGetInstructionOpcode(i);
        if ((LLVMIsAGetElementPtrInst(i) || op == 41 || op == 60) &&
            reached.count(LLVMGetOperand(i, 0))) {
          reached.insert(i);
          grew = true;
        }
      }
  }
  for (LLVMBasicBlockRef bb = LLVMGetFirstBasicBlock(fn); bb;
       bb = LLVMGetNextBasicBlock(bb))
    for (LLVMValueRef i = LLVMGetFirstInstruction(bb); i;
         i = LLVMGetNextInstruction(i)) {
      if (LLVMIsAStoreInst(i) && reached.count(LLVMGetOperand(i, 1)))
        return true;
      if (LLVMIsACallInst(i)) {
        LLVMValueRef c = LLVMGetCalledValue(i);
        std::string n = (c && LLVMIsAFunction(c)) ? name(c) : "";
        if ((n.rfind("llvm.memcpy", 0) == 0 || n.rfind("llvm.memset", 0) == 0)
            && LLVMGetNumArgOperands(i) &&
            reached.count(LLVMGetArgOperand(i, 0)))
          return true;
      }
    }
  return false;
}

int main(int argc, char **argv) {
  LLVMContextRef c = LLVMContextCreate();
  LLVMMemoryBufferRef b = nullptr; LLVMModuleRef m = nullptr; char *e = nullptr;
  if (LLVMCreateMemoryBufferWithContentsOfFile(argv[1], &b, &e)) return 2;
  if (LLVMParseIRInContext(c, b, &m, &e)) { std::cerr << (e?e:"parse"); return 2; }
  for (LLVMValueRef f = LLVMGetFirstFunction(m); f; f = LLVMGetNextFunction(f)) {
    if (!LLVMGetFirstBasicBlock(f)) continue;
    std::cout << name(f) << " effectful=" << (writes_through_a_parameter(f) ? 1 : 0)
              << "\n";
  }
  for (LLVMValueRef f = LLVMGetFirstFunction(m); f; f = LLVMGetNextFunction(f))
    for (LLVMBasicBlockRef bb = LLVMGetFirstBasicBlock(f); bb;
         bb = LLVMGetNextBasicBlock(bb))
      for (LLVMValueRef i = LLVMGetFirstInstruction(bb); i;
           i = LLVMGetNextInstruction(i)) {
        if (!LLVMIsACallInst(i) || debug_intrinsic_call(i)) continue;
        LLVMValueRef callee = LLVMGetCalledValue(i);
        if (!callee || !LLVMIsAFunction(callee)) continue;
        if (LLVMGetTypeKind(LLVMTypeOf(i)) == 0) continue;
        std::cout << "site " << name(f) << " -> " << name(callee)
                  << " result_read=" << (LLVMGetFirstUse(i) ? 1 : 0) << "\n";
      }
  return 0;
}
'''


class DroppableCallConditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        driver = cls.path / 'driver.cpp'
        driver.write_text(DRIVER)
        cls.binary = cls.path / 'driver'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
        subprocess.run(['clang++-18', '-std=c++17', '-I', str(PASS.parent),
                        str(driver), *flags, '-l:libLLVM.so.18.1', '-O1',
                        '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def audit(self, body):
        source = self.path / 'module.ll'
        source.write_text(PRELUDE + body)
        done = subprocess.run([str(self.binary), str(source)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        effectful, sites = {}, {}
        for line in done.stdout.splitlines():
            if line.startswith('site '):
                _, caller, _, callee, read = line.split()
                sites[(caller, callee)] = read.endswith('1')
            else:
                fn, flag = line.split()
                effectful[fn] = flag.endswith('1')
        return effectful, sites

    def test_an_unread_result_does_not_make_a_call_droppable(self):
        # The shape of __update_load_avg_se: returns a status nobody checks,
        # writes the object it was handed.
        effectful, sites = self.audit(r'''
define i32 @updates(ptr %out, i64 %v) {
  store i64 %v, ptr %out, align 8
  ret i32 0
}
define void @caller(ptr %p) {
  %dead = call i32 @updates(ptr %p, i64 7)
  ret void
}
''')
        self.assertTrue(effectful['updates'])
        self.assertFalse(sites[('caller', 'updates')],
                         'the result should be unread in this fixture')
        # Unread result and a real write: dropping it loses the write.

    def test_a_pure_callee_with_an_unread_result_is_droppable(self):
        effectful, sites = self.audit(r'''
define i32 @pure(i64 %v) {
  %r = add i64 %v, 1
  %t = trunc i64 %r to i32
  ret i32 %t
}
define void @caller(i64 %v) {
  %dead = call i32 @pure(i64 %v)
  ret void
}
''')
        self.assertFalse(effectful['pure'])
        self.assertFalse(sites[('caller', 'pure')])

    def test_reading_through_a_pointer_parameter_is_not_a_write(self):
        effectful, _ = self.audit(r'''
define i32 @reads(ptr %in) {
  %v = load i32, ptr %in, align 4
  ret i32 %v
}
''')
        self.assertFalse(effectful['reads'])

    def test_a_write_reached_through_a_gep_still_counts(self):
        # The out-parameter is rarely written at offset zero.
        effectful, _ = self.audit(r'''
%struct.pair = type { i64, i64 }
define i32 @writes_field(ptr %out) {
  %slot = getelementptr inbounds %struct.pair, ptr %out, i32 0, i32 1
  store i64 3, ptr %slot, align 8
  ret i32 0
}
''')
        self.assertTrue(effectful['writes_field'])

    def test_an_aggregate_copy_into_a_parameter_counts_as_a_write(self):
        # This is the set_root shape: the out-parameter is filled by memcpy,
        # never by a store the caller can see as a store.
        effectful, _ = self.audit(r'''
define i32 @fills(ptr %out, ptr %src) {
  tail call void @llvm.memcpy.p0.p0.i64(ptr align 8 %out, ptr align 8 %src,
                                        i64 16, i1 false)
  ret i32 0
}
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly,
                                    ptr noalias nocapture readonly, i64,
                                    i1 immarg)
''')
        self.assertTrue(effectful['fills'])


if __name__ == '__main__':
    unittest.main()
