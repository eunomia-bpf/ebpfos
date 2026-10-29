// SPDX-License-Identifier: GPL-2.0-only
#include "readonly_results.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
using namespace llvm;
static std::string code(Module &module) {
 auto copy=CloneModule(module);StripDebugInfo(*copy);
 std::string text;raw_string_ostream stream(text);copy->print(stream,nullptr);return text;
}
static void show(Module &module,unsigned phase) {
 for(Function &function:module) {
  auto *scope=function.getSubprogram();if(!scope)continue;
  auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations());if(!annotations)continue;
  for(const auto &operand:annotations->operands()) {
   auto *pair=dyn_cast_or_null<MDNode>(operand.get());
   auto *text=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
   if(text && text->getString().starts_with("ret:"))
    outs()<<phase<<","<<function.getName()<<","<<text->getString()<<"\n";
  }
 }
}
int main(int argc,char **argv) {
 assert(argc==2);LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);assert(module);
 auto before=code(*module);assert(ebpfos::describeReadonlyResults(*module));assert(before==code(*module));show(*module,0);
 auto *late=module->getNamedGlobal("late_bytes");assert(late);late->setSection(".ksyms");
 before=code(*module);assert(ebpfos::describeReadonlyResults(*module));assert(before==code(*module));show(*module,1);
 assert(!ebpfos::describeReadonlyResults(*module));
}
