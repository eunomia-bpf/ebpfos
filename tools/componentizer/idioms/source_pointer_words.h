// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// Recover the original pointer operands of an unchanged stored integer word.
// This establishes representation only: each operand still needs its own
// source origin, NULL, pointee, lifetime and publication checks. No IR changes.
// In particular, integer arithmetic, reloads and freeze cannot manufacture
// pointer evidence. A frozen poison word can become an arbitrary address.
inline bool sourcePointerWordOperands(llvm::Value *word,
    const llvm::DataLayout &layout, llvm::SmallVectorImpl<llvm::Value *> &operands) {
  using namespace llvm;
  operands.clear();
  unsigned bits=layout.getPointerSizeInBits(0);
  auto *pointerType=PointerType::get(word->getContext(),0);
  if (!word->getType()->isIntegerTy(bits) || layout.isNonIntegralPointerType(pointerType))
    return false;
  SmallVector<Value *,16> pending{word},grounded,leaves;
  SmallPtrSet<Value *,16> seen,known,uniqueLeaves;
  DenseMap<Value *,SmallVector<Value *,4>> parents;
  auto edge=[&](Value *parent,Value *child) {
    if (!child->getType()->isIntegerTy(bits))return false;
    parents[child].push_back(parent);pending.push_back(child);return true;
  };
  for (unsigned i=0;i<pending.size();++i) {
    Value *value=pending[i];
    if (!seen.insert(value).second)continue;
    Value *pointer=nullptr;
    if (auto *integer=dyn_cast<ConstantInt>(value);integer && integer->isZero())
      pointer=ConstantPointerNull::get(pointerType);
    else if (auto *operation=dyn_cast<Operator>(value);
        operation && operation->getOpcode()==Instruction::PtrToInt) {
      pointer=operation->getOperand(0);
      if (!pointer->getType()->isPointerTy() ||
          pointer->getType()->getPointerAddressSpace()!=0)return false;
    } else if (auto *select=dyn_cast<SelectInst>(value)) {
      if (!edge(value,select->getTrueValue()) || !edge(value,select->getFalseValue()))return false;
    } else if (auto *phi=dyn_cast<PHINode>(value)) {
      if (!phi->getNumIncomingValues())return false;
      for (Value *incoming:phi->incoming_values())if (!edge(value,incoming))return false;
    } else return false;
    if (pointer) {
      if (uniqueLeaves.insert(pointer).second)leaves.push_back(pointer);
      if (known.insert(value).second)grounded.push_back(value);
    }
  }
  // Every alternative must reach a real leaf. One seeded arm must not conceal
  // a separate unseeded cycle; a cycle itself is never a source of evidence.
  for (unsigned i=0;i<grounded.size();++i)
    for (Value *parent:parents.lookup(grounded[i]))
      if (known.insert(parent).second)grounded.push_back(parent);
  for (Value *value:seen)if (!known.contains(value))return false;
  operands.append(leaves.begin(),leaves.end());
  return !operands.empty();
}
} // namespace ebpfos
