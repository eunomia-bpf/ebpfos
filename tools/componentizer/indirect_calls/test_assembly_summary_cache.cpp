// SPDX-License-Identifier: GPL-2.0-only
#include "../static_calls/pass.cpp"
#include "llvm/AsmParser/Parser.h"
#include <cassert>

int main(int argc,char **argv) {
  assert(argc==2);
  for(bool sourceContract:{false,true}) {
    LLVMContext context;SMDiagnostic diagnostic;
    std::string text=R"(
      target triple = "x86_64-unknown-linux-gnu"
      module asm "# retained source assembly"
      define void @target() { ret void }
      define void @callee() {
        store ptr @target, ptr inttoptr (i64 4096 to ptr)
        ret void
      }
      define void @caller() {
      entry:
        call void @callee()
        ret void
      }
    )";
    auto module=parseAssemblyString(text,diagnostic,context);
    if(!module){diagnostic.print(argv[0],errs());return 1;}
    assert(!verifyModule(*module,&errs()));
    IRBuilder<> builder(module->getFunction("caller")->getEntryBlock().getTerminator());
    // Exercise the existing proof-call shape; this host fixture registers
    // no descriptor and is never emitted or loaded as an eBPF program.
    auto *call=cast<CallInst>(koperation_data::emitKoperation(builder,1234,0,{},64));
    if(sourceContract)ebpfos::describeSourceMemoryFreeKoperation(*call);
    assert(ebpfos::assemblyMemoryEffectsEligible(*call));
    std::string before;raw_string_ostream initial(before);module->print(initial,nullptr);initial.flush();
    Analysis source(*module,argv[1],false);IndirectAnalysis effects(source);
    auto memory=effects.callEffects(call);
    if(sourceContract) {
      assert(!memory.reads && !memory.writes);
      assert(!effects.assemblyEffects.count(call));
    } else assert(memory.writes);
    effects.discover();
    // The real callee's untyped store remains in the complete source ledger.
    assert(effects.opaqueWrites);
    bool calleeWrite=false;
    for(auto &row:effects.unattributedWrites)if(auto *object=row.getAsObject())
      calleeWrite|=object->getString("function")=="callee";
    assert(calleeWrite);
    std::string after;raw_string_ostream final(after);module->print(final,nullptr);final.flush();
    assert(before==after);
    outs()<<"source_contract="<<sourceContract<<" callee_write_retained=1 IR_unchanged=1\n";
  }
}
