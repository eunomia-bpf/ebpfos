// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// SelectionDAG can fold (p != NULL) | (q != NULL), or the corresponding
// conjunction of zero tests, into an OR of the address registers. BPF retains
// their pointer types: that operation is prohibited even when only its truth
// value is used. Keep the original predicates in separate control-flow blocks.
// No address bits, memory access, parameter contract or source effect changes.
inline unsigned lowerPointerPredicates(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF())return 0;
  auto pointerZero=[](Value *value) -> ICmpInst * {
    if (auto *extend=dyn_cast<ZExtInst>(value)) {
      if (!extend->getSrcTy()->isIntegerTy(1))return nullptr;
      value=extend->getOperand(0);
    }
    auto *compare=dyn_cast<ICmpInst>(value);
    return compare && compare->isEquality() &&
        compare->getOperand(0)->getType()->isPointerTy() &&
        (isa<ConstantPointerNull>(compare->getOperand(0)) ||
         isa<ConstantPointerNull>(compare->getOperand(1))) ? compare : nullptr;
  };
  unsigned count=0;
  for (Function &function:module) {
    SmallVector<BinaryOperator *,8> selected;
    for (Instruction &instruction:instructions(function)) {
      auto *binary=dyn_cast<BinaryOperator>(&instruction);
      if (binary && !binary->use_empty() &&
          (binary->getOpcode()==Instruction::Or || binary->getOpcode()==Instruction::And) &&
          pointerZero(binary->getOperand(0)) && pointerZero(binary->getOperand(1)))
        selected.push_back(binary);
    }
    for (BinaryOperator *binary:selected) {
      auto *head=binary->getParent();
      auto *tail=head->splitBasicBlock(binary,"pointer.predicate.join");
      auto *rhs=BasicBlock::Create(module.getContext(),"pointer.predicate.rhs",&function,tail);
      IRBuilder<> next(rhs);next.SetCurrentDebugLocation(binary->getDebugLoc());
      next.CreateBr(tail);
      head->getTerminator()->eraseFromParent();
      IRBuilder<> branch(head);branch.SetCurrentDebugLocation(binary->getDebugLoc());
      // A new branch must not make an unobserved poison condition immediate UB.
      // Freeze only the Boolean; this creates no pointer or memory facts.
      auto *condition=branch.CreateFreeze(pointerZero(binary->getOperand(0)));
      bool disjunction=binary->getOpcode()==Instruction::Or;
      branch.CreateCondBr(condition,disjunction ? tail : rhs,disjunction ? rhs : tail);
      auto *value=PHINode::Create(branch.getInt1Ty(),2,"pointer.predicate",binary);
      value->setDebugLoc(binary->getDebugLoc());
      value->addIncoming(branch.getInt1(disjunction),head);
      value->addIncoming(pointerZero(binary->getOperand(1)),rhs);
      IRBuilder<> result(binary);result.SetCurrentDebugLocation(binary->getDebugLoc());
      binary->replaceAllUsesWith(result.CreateZExtOrTrunc(value,binary->getType()));
      binary->eraseFromParent();++count;
      errs()<<"POINTER_PREDICATE_CFG "<<function.getName()<<'\n';
    }
  }
  return count;
}
} // namespace ebpfos
