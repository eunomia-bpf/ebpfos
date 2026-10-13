// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/ArrayRef.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"

namespace ebpfos::returning_steps {
// Source objects and their address observations belong to the initial path.
// A lifetime end is necessary, but does not by itself establish this: every
// address use must also be unreachable from every possible resume header.
inline bool prefixLocal(llvm::AllocaInst &allocation,
    llvm::ArrayRef<llvm::BasicBlock *> headers,
    const llvm::SmallPtrSetImpl<llvm::BasicBlock *> &resumed,
    llvm::DominatorTree &dominance,
    llvm::SmallPtrSetImpl<llvm::IntrinsicInst *> &preservedLifetimes) {
  using namespace llvm;
  if (!allocation.isStaticAlloca()) return false;
  SmallVector<Value *, 8> addresses{&allocation};
  SmallPtrSet<Value *, 16> seen;
  SmallVector<IntrinsicInst *, 4> ends;
  SmallVector<IntrinsicInst *, 4> lifetimes;
  for (unsigned i = 0; i < addresses.size(); ++i) {
    Value *address = addresses[i];
    if (!seen.insert(address).second) continue;
    for (User *user : address->users()) {
      if (isa<DbgInfoIntrinsic>(user)) continue;
      auto *inst = dyn_cast<Instruction>(user);
      if (!inst || resumed.contains(inst->getParent())) return false;
      if (auto *intrinsic = dyn_cast<IntrinsicInst>(inst);
          intrinsic && (intrinsic->getIntrinsicID() == Intrinsic::lifetime_start ||
                        intrinsic->getIntrinsicID() == Intrinsic::lifetime_end)) {
        lifetimes.push_back(intrinsic);
        if (intrinsic->getIntrinsicID() == Intrinsic::lifetime_end &&
            intrinsic->getArgOperand(1)->stripPointerCasts() == &allocation) {
          auto *bytes = dyn_cast<ConstantInt>(intrinsic->getArgOperand(0));
          const auto size = allocation.getModule()->getDataLayout().getTypeAllocSize(
              allocation.getAllocatedType());
          if (bytes && !size.isScalable() &&
              (bytes->isMinusOne() || bytes->equalsInt(size.getFixedValue()))) ends.push_back(intrinsic);
        }
      }
      if (inst->getType()->isPointerTy()) {
        // Only transparent address derivations establish the same object.
        // A returned pointer, pointer load, select or join is not such a use.
        if (!isa<GetElementPtrInst>(inst) && !isa<BitCastInst>(inst) &&
            !isa<AddrSpaceCastInst>(inst)) return false;
        addresses.push_back(inst);
      }
    }
  }
  for (BasicBlock *header : headers) {
    bool ended = false;
    for (IntrinsicInst *end : ends)
      ended |= dominance.dominates(end, &*header->getFirstInsertionPt());
    if (!ended) return false;
  }
  for (IntrinsicInst *lifetime : lifetimes) preservedLifetimes.insert(lifetime);
  return true;
}
} // namespace ebpfos::returning_steps
