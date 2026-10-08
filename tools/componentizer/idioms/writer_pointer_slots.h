// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "bounded_writer_offsets.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// Prove offset congruence relative to an argument, not hardware alignment or
// lifetime. Every GEP coefficient must preserve a complete slot boundary.
inline bool writerOffsetMultiple(llvm::Value *address,uint64_t width,
                                  const llvm::DataLayout &layout) {
  using namespace llvm;
  if(width!=8 || layout.getIndexSizeInBits(0)!=64)return false;
  SmallPtrSet<Value *,32> active;unsigned remaining=256;
  auto visit=[&](auto &&self,Value *value)->bool {
    if(!remaining || !value->getType()->isPointerTy() ||
        value->getType()->getPointerAddressSpace() || !active.insert(value).second)return false;
    --remaining;
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(isa<Argument>(value))return true;
    if(auto *gep=dyn_cast<GEPOperator>(value)) {
      MapVector<Value *,APInt> indices;APInt constant(64,0);
      if(!gep->collectOffset(layout,64,indices,constant) ||
          constant.getSExtValue()%int64_t(width) || !self(self,gep->getPointerOperand()))return false;
      for(auto &[index,scale]:indices)
        if(scale.getSExtValue()%int64_t(width))return false;
      return true;
    }
    if(auto *cast=dyn_cast<BitCastOperator>(value))return self(self,cast->getOperand(0));
    if(auto *phi=dyn_cast<PHINode>(value)) {
      if(!phi->getNumIncomingValues())return false;
      for(Value *input:phi->incoming_values())if(!self(self,input))return false;
      return true;
    }
    if(auto *choice=dyn_cast<SelectInst>(value))
      return self(self,choice->getTrueValue()) && self(self,choice->getFalseValue());
    return false;
  };
  return visit(visit,address);
}
// A bounded array access may erase a slot or store a within-record link only
// when every possible destination is a complete mutable declared slot. The
// interval is conservative; the original index and store stay unchanged.
template<class PointerSpan>
inline bool writerPointerSlots(WriterOffsets range,llvm::Value *address,
                                uint64_t width,const llvm::DataLayout &layout,
                                PointerSpan pointerSpan) {
  if(range.low==range.high)return range.low>=0 && pointerSpan(range.low,width);
  if(width!=8 || range.low<0 || range.high<range.low ||
      range.low%width || range.high%width || range.high-range.low>65536 ||
      !writerOffsetMultiple(address,width,layout))return false;
  for(int64_t offset=range.low;;offset+=width) {
    if(!pointerSpan(offset,width))return false;
    if(offset==range.high)break;
  }
  return true;
}
} // namespace ebpfos
