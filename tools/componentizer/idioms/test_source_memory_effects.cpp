// SPDX-License-Identifier: GPL-2.0-only
#include "source_memory_effects.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
int main() {
  using namespace llvm;
  const char *source=R"(
    declare void @opaque(ptr) memory(none)
    declare void @observe(ptr) memory(read)
    declare i64 @llvm.ctpop.i64(i64)
    declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)
    declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture)
    define internal void @known(ptr %p) { store i64 1, ptr %p ret void }
    define available_externally void @unretained(ptr %p) { ret void }
    define weak void @replaceable(ptr %p) { ret void }
    @fixed_alias = alias void(ptr), ptr @known
    @weak_alias = weak alias void(ptr), ptr @known
    @fixed_chain = alias void(ptr), ptr @fixed_alias
    @weak_odr_alias = weak_odr alias void(ptr), ptr @known
    define void @probe(ptr %p, ptr %fn, i64 %x) {
      call void @opaque(ptr %p) memory(none)
      call void @observe(ptr %p) memory(read)
      call void %fn(ptr %p) memory(none)
      call void asm sideeffect "callq concealed_writer", ""() memory(none)
      call void @known(ptr %p) memory(none)
      call void @unretained(ptr %p) memory(none)
      call void @replaceable(ptr %p) memory(none)
      %a=call i64 @llvm.ctpop.i64(i64 %x)
      call void @llvm.memset.p0.i64(ptr %p, i8 0, i64 8, i1 false) memory(none)
      call void @llvm.lifetime.end.p0(i64 8, ptr %p) memory(none)
      call void @known(ptr %p) [ "unknown.writer"(ptr %p) ]
      call fastcc void @known(ptr %p)
      call void @known()
      call void @fixed_alias(ptr %p)
      call void @weak_alias(ptr %p)
      call void @fixed_chain(ptr %p)
      call void @weak_odr_alias(ptr %p)
      ret void
    }
  )";
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseAssemblyString(source,diagnostic,context);
  if(!module){diagnostic.print("source-memory-effects",errs());return 1;}
  assert(!verifyModule(*module,&errs()));
  bool expected[]={true,true,true,true,false,true,true,false,true,true,true,true,true,
      false,true,false,false};
  unsigned index=0;
  for(Instruction &instruction:instructions(module->getFunction("probe")))
    if(auto *call=dyn_cast<CallBase>(&instruction)) {
      assert(index<std::size(expected));
      assert(ebpfos::sourceCallNeedsWriterProof(*call)==expected[index++]);
    }
  assert(index==std::size(expected));
  // Mutable intrinsic attributes cannot change the intrinsic's semantics.
  module->getFunction("llvm.ctpop.i64")->setMemoryEffects(MemoryEffects::unknown());
  for(Instruction &instruction:instructions(module->getFunction("probe")))
    if(auto *call=dyn_cast<CallBase>(&instruction);call && call->getIntrinsicID()==Intrinsic::ctpop)
      assert(!ebpfos::sourceCallNeedsWriterProof(*call));
  outs()<<"SOURCE_MEMORY_EFFECT_CONTROLS "<<index+1<<"\n";
}
