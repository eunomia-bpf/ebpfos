// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include "llvm/Analysis/InlineCost.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace component_link {
// A source-target aggregate register ABI need not match the BPF frontend ABI.
// For bound direct-call helpers ordinary LLVM inlining removes those calls while
// keeping the complete source body and its debug scopes. A noinline size/stack
// hint cannot make this source ABI callable on BPF; admission still checks the
// resulting body and stack against the unchanged verifier limits. No return buffer,
// pointer permission, different callee implementation or BPF bytecode is made.
inline bool inlineRegisterResults(llvm::Module &module) {
  using namespace llvm;
  // A public definition can be inlined at its real calls without changing its
  // exported prototype or removing the definition. Require a bound, strong
  // definition: a preemptable/weak symbol may name a different implementation.
  auto bound=[](Function &function) {
    return function.hasLocalLinkage() ||
        (function.isDSOLocal() && !function.isInterposable());
  };
  auto acyclicAggregateCalls=[&](Function *root) {
    SmallPtrSet<Function *,16> active,complete;
    std::function<bool(Function *)> visit=[&](Function *function) {
      if (complete.contains(function))return true;
      if (!active.insert(function).second)return false;
      for (Instruction &instruction:instructions(function)) {
        auto *call=dyn_cast<CallBase>(&instruction);
        if (!call || call->isInlineAsm())continue;
        auto *callee=call->getCalledFunction();
        // Ordinary callees remain calls after inlining. Their availability,
        // effects and verification obligations are unchanged. Only a cycle
        // among inlineable aggregate helpers can repeat this transformation.
        if (callee && !callee->isDeclaration() && bound(*callee) &&
            callee->getReturnType()->isAggregateType() &&
            !callee->hasFnAttribute(Attribute::OptimizeNone) && !visit(callee))return false;
      }
      active.erase(function);complete.insert(function);return true;
    };
    return visit(root);
  };
  bool changed=false;
  for (;;) {
    SmallVector<CallInst *,8> selected;
    for (Function &function:module) {
      if (function.isDeclaration() || !bound(function) ||
          !function.getReturnType()->isAggregateType() || function.isVarArg() ||
          function.hasFnAttribute(Attribute::OptimizeNone) ||
          !isInlineViable(function).isSuccess() || !acyclicAggregateCalls(&function))continue;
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
