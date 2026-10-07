// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include "llvm/Analysis/InlineCost.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace component_link {
// A source-target aggregate register ABI need not match the BPF frontend ABI.
// Inside a closed component ordinary LLVM inlining removes those calls while
// keeping the complete source body and its debug scopes. No return buffer,
// pointer permission, different callee implementation or BPF bytecode is made.
inline bool inlineRegisterResults(llvm::Module &module) {
  using namespace llvm;
  auto acyclicClosure=[](Function *root) {
    SmallPtrSet<Function *,16> active,complete;
    std::function<bool(Function *)> visit=[&](Function *function) {
      if (complete.contains(function))return true;
      if (!active.insert(function).second)return false;
      for (Instruction &instruction:instructions(function)) {
        auto *call=dyn_cast<CallBase>(&instruction);
        if (!call || call->isInlineAsm())continue;
        auto *callee=call->getCalledFunction();
        if (!callee || (!callee->isIntrinsic() &&
            (callee->isDeclaration() || !visit(callee))))return false;
      }
      active.erase(function);complete.insert(function);return true;
    };
    return visit(root);
  };
  bool changed=false;
  for (;;) {
    SmallVector<CallInst *,8> selected;
    for (Function &function:module) {
      if (function.isDeclaration() || !function.hasLocalLinkage() ||
          !function.getReturnType()->isAggregateType() || function.isVarArg() ||
          function.hasFnAttribute(Attribute::NoInline) ||
          !isInlineViable(function).isSuccess() || !acyclicClosure(&function))continue;
      bool direct=true;
      for (User *user:function.users()) {
        auto *call=dyn_cast<CallInst>(user);
        direct &= call && call->getCalledFunction()==&function &&
            call->getFunctionType()==function.getFunctionType() &&
            !call->isMustTailCall() && call->getFunction()!=&function;
      }
      if (!direct)continue; // Escaping/indirect interfaces need a linked ABI.
      for (User *user:function.users())selected.push_back(cast<CallInst>(user));
    }
    if (selected.empty())break;
    unsigned inlined=0;
    for (CallInst *call:selected) {
      Function *callee=call->getCalledFunction();
      if (auto *fields=callee->getMetadata("ebpfos.source.write.fields")) {
        SmallVector<Metadata *,5> description={
            MDString::get(module.getContext(),callee->getName()),fields,
            callee->getMetadata("ebpfos.source.write.ranges"),
            callee->getMetadata("ebpfos.source.write.globals")};
        if (auto *bits=callee->getMetadata("ebpfos.source.write.bitfields"))description.push_back(bits);
        auto *declaration=MDNode::get(module.getContext(),description);
        for (Instruction &instruction:instructions(callee))
          if (isa<StoreInst>(instruction) || isa<AtomicRMWInst>(instruction) ||
              isa<AtomicCmpXchgInst>(instruction) || isa<MemIntrinsic>(instruction))
            if (!instruction.getMetadata("ebpfos.source.write.function")) {
              instruction.setMetadata("ebpfos.source.write.function",declaration);
              changed=true;
            }
      }
      std::string name=callee->getName().str();
      InlineFunctionInfo information;
      if (!InlineFunction(*call,information).isSuccess())continue;
      errs()<<"REGISTER_RESULT_INLINE "<<name<<'\n';++inlined;
    }
    if (!inlined)break;
    changed=true;
  }
  return changed;
}
} // namespace component_link
