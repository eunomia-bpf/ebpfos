// SPDX-License-Identifier: GPL-2.0-only
#include "pointer_field_postconditions.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  bool before=argc==2 && StringRef(argv[1])=="--before";
  struct Case {const char *assembly;bool preserves;};
  const Case cases[]={
    {"lock addl $$0,-4(%rsp)",true},
    {"lock; andw $$-1,-2(%rsp)",true},
    {"lock; xorq $$0,-8(%rsp)",true},
    {"addl $$0,-4(%rsp)",false},
    {"lock; addl $$0,(%rax)",false},
    {"lock; addl $$1,-4(%rsp)",false},
    {"subq $$8,%rsp; lock; addl $$0,-4(%rsp)",false},
  };
  unsigned checks=0;
  for(auto test:cases) {
    LLVMContext context;SMDiagnostic error;
    std::string ir="target triple=\"x86_64-pc-linux-gnu\"\n"
      "target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n"
      "define void @constructor(ptr %cell,ptr %value) {\n"
      "store ptr %value,ptr %cell\ncall void asm sideeffect \"";
    ir+=test.assembly;ir+="\",\"~{memory},~{flags}\"()\nret void\n}\n";
    auto module=parseAssemblyString(ir,error,context);
    if(!module){error.print(argv[0],errs());return 2;}
    Function &function=*module->getFunction("constructor");
    StoreInst *store=nullptr;CallBase *call=nullptr;
    for(Instruction &instruction:instructions(function)) {
      if(auto *s=dyn_cast<StoreInst>(&instruction))store=s;
      if(auto *c=dyn_cast<CallBase>(&instruction))call=c;
    }
    std::string initial;raw_string_ostream initialStream(initial);
    module->print(initialStream,nullptr);initialStream.flush();
    DominatorTree dominance(function);
    TargetLibraryInfoImpl impl(Triple(module->getTargetTriple()));
    TargetLibraryInfo library(impl);AssumptionCache assumptions(function);
    BasicAAResult basic(module->getDataLayout(),function,library,assumptions,&dominance);
    AAResults aliases(library);aliases.addAAResult(basic);
    MemoryLocation cell(store->getPointerOperand(),LocationSize::precise(8));
    bool expected=test.preserves && !before;
    assert(ebpfos::sourceCallMayWriteField(*call,cell,aliases,module->getDataLayout())==!expected);
    auto result=ebpfos::pointerFieldResult(*store,dominance);
    assert((result.value==function.getArg(1))==expected);
    // A value summary supplies no no-read, pointer, lifetime or phase fact.
    assert(ebpfos::sourceCallMayWriteField(*call,cell,aliases,module->getDataLayout(),true));
    std::string final;raw_string_ostream finalStream(final);
    module->print(finalStream,nullptr);finalStream.flush();assert(initial==final);
    checks+=4;
  }
  outs()<<"ATOMIC_STACK_FIELD_VALUE_CHECKS "<<checks<<'\n';
}
