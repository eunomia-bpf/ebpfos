// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Support/KnownBits.h"

namespace ebpfos {
struct WriterOffsets {
  int64_t low=0,high=0;
  bool operator==(const WriterOffsets &other) const {
    return low==other.low && high==other.high;
  }
};
// Intersect ordinary value/guard ranges with LLVM's induction range. This
// analyzes the original loop; it adds no bound, assumption or runtime clamp.
inline llvm::ConstantRange writerIndexRange(llvm::Value *index,
                                            llvm::Instruction &context) {
  using namespace llvm;
  const auto &layout=context.getModule()->getDataLayout();
  AssumptionCache assumptions(*context.getFunction());
  LazyValueInfo guarded(&assumptions,&layout);
  auto range=computeConstantRange(index,true).intersectWith(
      ConstantRange::fromKnownBits(computeKnownBits(index,layout),true),ConstantRange::Signed);
  range=range.intersectWith(guarded.getConstantRange(index,&context,false),ConstantRange::Signed);
  DominatorTree dominators(*context.getFunction());
  LoopInfo loops(dominators);
  TargetLibraryInfoImpl library(Triple(context.getModule()->getTargetTriple()));
  TargetLibraryInfo target(library);
  ScalarEvolution evolution(*context.getFunction(),target,assumptions,dominators,loops);
  return range.intersectWith(evolution.getSignedRange(evolution.getSCEV(index)),ConstantRange::Signed);
}
// Enclose every source GEP offset using LLVM's signed index ranges. Retain
// the index, arithmetic and source guards; this supplies no optimizer fact,
// object or verifier bound. Overflow and unknown ranges remain unsupported.
inline bool advanceWriterOffsets(llvm::GetElementPtrInst &gep,
    const llvm::DataLayout &layout,WriterOffsets &offset) {
  using namespace llvm;
  if(gep.getPointerAddressSpace() || layout.getIndexSizeInBits(0)!=64)return false;
  MapVector<Value *,APInt> indices;APInt constant(64,0);
  if(!gep.collectOffset(layout,64,indices,constant) ||
      __builtin_add_overflow(offset.low,constant.getSExtValue(),&offset.low) ||
      __builtin_add_overflow(offset.high,constant.getSExtValue(),&offset.high))return false;
  for(auto &[index,scale]:indices) {
    if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return false;
    auto range=writerIndexRange(index,gep);
    if(range.isEmptySet() || range.isFullSet())return false;
    int64_t low,high;
    if(__builtin_mul_overflow(range.getSignedMin().getSExtValue(),scale.getSExtValue(),&low) ||
        __builtin_mul_overflow(range.getSignedMax().getSExtValue(),scale.getSExtValue(),&high))return false;
    if(low>high)std::swap(low,high);
    if(__builtin_add_overflow(offset.low,low,&offset.low) ||
        __builtin_add_overflow(offset.high,high,&offset.high))return false;
  }
  return offset.high>=offset.low;
}
} // namespace ebpfos
