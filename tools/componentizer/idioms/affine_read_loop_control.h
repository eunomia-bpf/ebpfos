// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/LoopInfo.h"
#include <functional>
#include <optional>

namespace ebpfos {
// The complete source effect proof must already establish deterministic,
// ordinary read-only transitions and source progress. Output accumulators do
// not enlarge the period when they cannot change whether the loop continues.
inline std::optional<unsigned> affineReadLoopControlBits(llvm::Loop &loop) {
  using namespace llvm;
  auto *latch=loop.getLoopLatch(),*outside=loop.getLoopPredecessor();
  if(!latch || !outside || !loop.getSubLoops().empty())return std::nullopt;
  SmallVector<BasicBlock *,4> exits;loop.getExitingBlocks(exits);
  if(exits.empty())return std::nullopt;
  // Include the control dependence of reaching an exit, not just its value.
  // Cut the original backedge; the complete source proof already established
  // that the remaining traversal is acyclic. Output-only decisions after all
  // exit tests cannot affect whether another traversal is taken.
  SmallPtrSet<BasicBlock *,32> prefix;
  SmallVector<BasicBlock *,16> pending(exits.begin(),exits.end());
  while(!pending.empty()) {
    BasicBlock *block=pending.pop_back_val();
    if(!prefix.insert(block).second || block==loop.getHeader())continue;
    for(BasicBlock *prior:predecessors(block))if(loop.contains(prior))pending.push_back(prior);
  }
  const auto &layout=loop.getHeader()->getModule()->getDataLayout();
  DenseMap<PHINode *,unsigned> cursors;
  for(PHINode &phi:loop.getHeader()->phis()) {
    if(phi.getNumIncomingValues()!=2)continue;
    Value *next=phi.getIncomingValueForBlock(latch);
    if(next==&phi){cursors[&phi]=0;continue;}
    std::optional<APInt> stride;
    if(phi.getType()->isIntegerTy()) {
      auto *add=dyn_cast<BinaryOperator>(next);
      if(add && add->getOpcode()==Instruction::Add) {
        ConstantInt *step=nullptr;
        if(add->getOperand(0)==&phi)step=dyn_cast<ConstantInt>(add->getOperand(1));
        else if(add->getOperand(1)==&phi)step=dyn_cast<ConstantInt>(add->getOperand(0));
        if(step)stride=step->getValue();
      }
    } else if(phi.getType()->isPointerTy() && !layout.isNonIntegralPointerType(phi.getType())) {
      auto *gep=dyn_cast<GetElementPtrInst>(next);
      if(gep && gep->getPointerOperand()==&phi) {
        APInt offset(layout.getIndexTypeSizeInBits(phi.getType()),0);
        if(gep->accumulateConstantOffset(layout,offset))stride=offset;
      }
    }
    if(stride)cursors[&phi]=stride->getBitWidth()-stride->countTrailingZeros();
  }
  unsigned bits=0;SmallPtrSet<Value *,32> visited;
  std::function<bool(Value *)> account=[&](Value *value) {
    if(loop.isLoopInvariant(value))return true;
    if(auto *phi=dyn_cast<PHINode>(value)) {
      auto cursor=cursors.find(phi);
      // A merge can depend on which predecessor ran even when its incoming
      // values are constants. Do not omit that control dependence.
      if(cursor==cursors.end())return false;
      bits=std::max(bits,cursor->second);return true;
    }
    if(!visited.insert(value).second)return true;
    auto *instruction=dyn_cast<Instruction>(value);if(!instruction)return false;
    for(Value *operand:instruction->operands())if(!account(operand))return false;
    return true;
  };
  for(BasicBlock *exit:prefix) {
    Instruction *test=exit->getTerminator();
    if(auto *branch=dyn_cast<BranchInst>(test)) {
      if(branch->isConditional() && !account(branch->getCondition()))return std::nullopt;
    } else if(auto *select=dyn_cast<SwitchInst>(test)) {
      if(!account(select->getCondition()))return std::nullopt;
    } else return std::nullopt;
  }
  return bits ? std::optional<unsigned>(bits) : std::nullopt;
}
} // namespace ebpfos
