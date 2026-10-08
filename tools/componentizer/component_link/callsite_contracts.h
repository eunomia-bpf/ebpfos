// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include <memory>

namespace component_link {
inline bool observesPointerValue(llvm::Argument &argument) {
  using namespace llvm;
  SmallVector<Argument *, 16> pending{&argument};
  SmallPtrSet<Argument *, 16> seen;
  while (!pending.empty()) {
    auto *next = pending.pop_back_val();
    if (!seen.insert(next).second) continue;
    if (next->hasNonNullAttr() || next->hasByValAttr() ||
        next->getDereferenceableBytes() || next->getDereferenceableOrNullBytes()) return true;
    for (Use &use : next->uses()) {
      if (isa<DbgVariableIntrinsic>(use.getUser())) continue;
      auto *call = dyn_cast<CallBase>(use.getUser());
      if (!call || !call->isArgOperand(&use)) return true;
      auto *callee = call->getCalledFunction();
      unsigned index = call->getArgOperandNo(&use);
      if (!callee || callee->isDeclaration() || index >= callee->arg_size() ||
          call->paramHasAttr(index, Attribute::ByVal) ||
          call->paramHasAttr(index, Attribute::InAlloca) ||
          call->paramHasAttr(index, Attribute::Preallocated)) return true;
      pending.push_back(callee->getArg(index));
    }
  }
  return false;
}
// Close only original private, direct-call interfaces. A dereference in the
// callee is not evidence: Linux deliberately uses null_pointer_is_valid.
// LLVM's value analysis must establish non-nullness at every incoming call.
// Keep the fact on the physical formal when extraction exports that body.
inline unsigned inferCallsiteContracts(llvm::Module &module) {
  using namespace llvm;
  DenseMap<Function *,std::unique_ptr<DominatorTree>> dominators;
  unsigned total = 0, changed;
  do {
    changed = 0;
    for (Function &function : module) {
      if (!function.hasLocalLinkage() || function.isDeclaration() ||
          function.isVarArg() || function.use_empty() || function.isUsedByMetadata()) continue;
      SmallVector<CallBase *, 8> calls;
      bool closed = true;
      for (Use &use : function.uses()) {
        auto *call = dyn_cast<CallBase>(use.getUser());
        if (!call || !call->isCallee(&use) || call->getCalledFunction() != &function ||
            call->getFunctionType() != function.getFunctionType() ||
            call->hasOperandBundles()) { closed = false; break; }
        calls.push_back(call);
      }
      if (!closed) continue;
      for (Argument &argument : function.args()) {
        if (!argument.getType()->isPointerTy() ||
            argument.getType()->getPointerAddressSpace() || argument.hasNonNullAttr()) continue;
        // Preserve zero-extent contracts for pointers ignored throughout their
        // forwarding graph; imposing a memory prototype would add no safety.
        if (!observesPointerValue(argument)) continue;
        bool known = llvm::all_of(calls, [&](CallBase *call) {
          // The context instruction alone does not expose guarding branches
          // to ValueTracking. CFGs stay unchanged while these facts propagate.
          auto &tree=dominators[call->getFunction()];
          if (!tree)tree=std::make_unique<DominatorTree>(*call->getFunction());
          return isKnownNonZero(call->getArgOperand(argument.getArgNo()),
              module.getDataLayout(), 0, nullptr, call, tree.get());
        });
        if (known) { argument.addAttr(Attribute::NonNull); ++changed; }
      }
    }
    total += changed;
  } while (changed);
  return total;
}
} // namespace component_link
