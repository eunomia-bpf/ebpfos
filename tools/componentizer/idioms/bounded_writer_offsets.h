// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LazyValueInfo.h"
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
  AssumptionCache assumptions(*gep.getFunction());
  LazyValueInfo guarded(&assumptions,&layout);
  for(auto &[index,scale]:indices) {
    if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return false;
    auto known=computeKnownBits(index,layout);
    auto range=computeConstantRange(index,true).intersectWith(
        ConstantRange::fromKnownBits(known,true),ConstantRange::Signed);
    range=range.intersectWith(guarded.getConstantRange(index,&gep,false),ConstantRange::Signed);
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
