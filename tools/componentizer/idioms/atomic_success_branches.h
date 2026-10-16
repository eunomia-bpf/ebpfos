// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// Strong cmpxchg succeeds exactly when its returned old value equals the
// expected operand. Express that comparison late so BPF can branch on it
// directly, instead of materializing and testing an intermediate i1. The
// original atomic effect, ordering, volatility and metadata stay intact.
// Weak cmpxchg may fail spuriously even when the values are equal.
inline unsigned lowerAtomicSuccessBranches(llvm::Module &module) {
 using namespace llvm;
 if(!Triple(module.getTargetTriple()).isBPF())return 0;
 SmallVector<ExtractValueInst *,8> work;
 for(auto &function:module)for(auto &instruction:instructions(function)) {
  auto *success=dyn_cast<ExtractValueInst>(&instruction);
  if(!success || success->getNumIndices()!=1 || *success->idx_begin()!=1)continue;
  auto *atomic=dyn_cast<AtomicCmpXchgInst>(success->getAggregateOperand());
  if(!atomic || atomic->isWeak() ||
     isa<UndefValue>(atomic->getCompareOperand()) ||
     isa<PoisonValue>(atomic->getCompareOperand()) ||
     !(atomic->getCompareOperand()->getType()->isIntegerTy(32) ||
       atomic->getCompareOperand()->getType()->isIntegerTy(64)))continue;
  bool branch=false,other=false;
  for(auto *user:success->users()) {
   if(isa<DbgInfoIntrinsic>(user))continue;
   auto *jump=dyn_cast<BranchInst>(user);
   if(!jump || !jump->isConditional() || jump->getCondition()!=success) {other=true;break;}
   branch=true;
  }
  if(branch && !other)work.push_back(success);
 }
 for(auto *success:work) {
  auto *atomic=cast<AtomicCmpXchgInst>(success->getAggregateOperand());
  // A second use of an undef-capable SSA value may choose different bits.
  // Freeze once at the atomic and share that exact operand with the branch.
  // Defined source values are unchanged; literal undefined/poison operands
  // above stay available to the existing source audit rather than being hidden.
  IRBuilder<> atAtomic(atomic);atAtomic.SetCurrentDebugLocation(atomic->getDebugLoc());
  Value *expected=atomic->getCompareOperand();
  if(!isa<ConstantInt>(expected) && !isa<FreezeInst>(expected)) {
   expected=atAtomic.CreateFreeze(expected,"atomic.expected");
   atomic->setOperand(1,expected);
  }
  IRBuilder<> builder(success);builder.SetCurrentDebugLocation(success->getDebugLoc());
  Value *old=builder.CreateExtractValue(atomic,0,"atomic.old");
  Value *condition=builder.CreateICmpEQ(old,expected,"atomic.success");
  success->replaceAllUsesWith(condition);
  errs()<<"atomic_success_branch "<<success->getFunction()->getName()<<'\n';
  success->eraseFromParent();
 }
 return work.size();
}
} // namespace ebpfos
