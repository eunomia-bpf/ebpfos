// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include <optional>

namespace ebpfos {
// Called only after the complete source loop has a progress, determinism and
// read-only proof. Independent constant-stride words repeat jointly after the
// largest power-of-two period. A cached ordinary read is determined by its
// cursor only when both the initial and backedge operands match exactly.
inline std::optional<unsigned> affineReadLoopStateBits(llvm::Loop &loop) {
  using namespace llvm;
  auto *latch=loop.getLoopLatch(),*outside=loop.getLoopPredecessor();
  if(!latch || !outside)return std::nullopt;
  const auto &layout=loop.getHeader()->getModule()->getDataLayout();
  SmallVector<PHINode *,8> affine,reads;
  unsigned bits=0;
  for(PHINode &phi:loop.getHeader()->phis()) {
    if(phi.getNumIncomingValues()!=2)return std::nullopt;
    Value *next=phi.getIncomingValueForBlock(latch);
    if(next==&phi){affine.push_back(&phi);continue;}
    std::optional<APInt> stride;
    if(phi.getType()->isIntegerTy()) {
      auto *add=dyn_cast<BinaryOperator>(next);
      if(add && add->getOpcode()==Instruction::Add) {
        ConstantInt *constant=nullptr;
        if(add->getOperand(0)==&phi)constant=dyn_cast<ConstantInt>(add->getOperand(1));
        else if(add->getOperand(1)==&phi)constant=dyn_cast<ConstantInt>(add->getOperand(0));
        if(constant)stride=constant->getValue();
      }
    } else if(phi.getType()->isPointerTy() && !layout.isNonIntegralPointerType(phi.getType())) {
      auto *gep=dyn_cast<GetElementPtrInst>(next);
      if(gep && gep->getPointerOperand()==&phi) {
        APInt offset(layout.getIndexTypeSizeInBits(phi.getType()),0);
        if(gep->accumulateConstantOffset(layout,offset))stride=offset;
      }
    }
    if(stride) {
      bits=std::max(bits,stride->getBitWidth()-stride->countTrailingZeros());
      affine.push_back(&phi);
    } else reads.push_back(&phi);
  }
  for(auto *phi:reads) {
    auto *initial=dyn_cast<LoadInst>(phi->getIncomingValueForBlock(outside));
    auto *next=dyn_cast<LoadInst>(phi->getIncomingValueForBlock(latch));
    if(!initial || !next || initial->isAtomic() || initial->isVolatile() ||
        next->isAtomic() || next->isVolatile() || initial->getType()!=next->getType())return std::nullopt;
    bool matched=false;
    for(auto *cursor:affine)
      if(initial->getPointerOperand()==cursor->getIncomingValueForBlock(outside) &&
          next->getPointerOperand()==cursor->getIncomingValueForBlock(latch)) {matched=true;break;}
    if(!matched)return std::nullopt;
  }
  // Initial cached values can precede initialization writes outside the loop.
  // After one transition they are fresh functions of the cursors. Cover that
  // transient as well: period+1 is at most twice the cursor period.
  return bits ? std::optional<unsigned>(bits+!reads.empty()) : std::nullopt;
}
} // namespace ebpfos
