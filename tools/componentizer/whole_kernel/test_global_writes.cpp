// SPDX-License-Identifier: GPL-2.0-only
#include "global_writes.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==2);LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);assert(module);
  auto executable=[](Module &module) {
    auto copy=CloneModule(module);StripDebugInfo(*copy);
    // Source ownership is compiler bookkeeping, separate from executable IR.
    ebpfos::stripSourceScopeRecords(*copy);
    std::string text;raw_string_ostream output(text);copy->print(output,nullptr);
    return text;
  };
  auto original=executable(*module);
  auto count=[](Module &module) {
    unsigned result=0;
    for(Function &function:module)result+=function.getInstructionCount();
    return result;
  };
  unsigned instructions=count(*module);
  assert(ebpfos::describeKernelGlobalWrites(*module));
  assert(!ebpfos::describeKernelGlobalWrites(*module));
  assert(!verifyModule(*module,&errs()) && count(*module)==instructions);
  assert(executable(*module)==original);
  for(Function &function:*module)if(auto *scope=function.getSubprogram()) {
    auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations());
    if(annotations)for(const auto &operand:annotations->operands())if(auto *pair=dyn_cast_or_null<MDNode>(operand.get()))
      if(pair->getNumOperands()==2)if(auto *value=dyn_cast<MDString>(pair->getOperand(1)))
        outs()<<function.getName()<<','<<value->getString()<<'\n';
  }
  // A changed source body must not inherit an earlier emission's permission.
  for(Function &function:*module)for(auto &block:function)
    for(auto it=block.begin();it!=block.end();) {
      Instruction &instruction=*it++;
      if(isa<StoreInst>(instruction))instruction.eraseFromParent();
    }
  assert(ebpfos::describeKernelGlobalWrites(*module));
  assert(!ebpfos::describeKernelGlobalWrites(*module));
  for(Function &function:*module)if(auto *scope=function.getSubprogram())
    if(auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations()))
    for(const auto &operand:annotations->operands())if(auto *pair=dyn_cast_or_null<MDNode>(operand.get()))
      if(pair->getNumOperands()==2)if(auto *value=dyn_cast<MDString>(pair->getOperand(1)))
        assert(!value->getString().starts_with("write:kernel_global:"));
  assert(!verifyModule(*module,&errs()));
}
