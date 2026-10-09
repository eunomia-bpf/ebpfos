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
#include <optional>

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
// A join carries the union of every incoming offset from this exact argument.
// Analyze all arms independently. A header recurrence is bounded only by the
// original loop's proven maximum trip count and every backedge's offset from
// that exact PHI. Foreign roots and unknown/cross-coupled cycles fail.
inline std::optional<WriterOffsets> writerBackedgeOffsets(llvm::Value *value,
    llvm::PHINode &root,const llvm::DataLayout &layout) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active;
  auto visit=[&](auto &&self,Value *value)->std::optional<WriterOffsets> {
    if(value==&root)return WriterOffsets{};
    if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
        !active.insert(value).second)return {};
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;~Pop(){active.erase(value);} } pop{active,value};
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      auto offset=self(self,gep->getPointerOperand());
      if(!offset || !advanceWriterOffsets(*gep,layout,*offset))return {};
      return offset;
    }
    if(auto *cast=dyn_cast<BitCastInst>(value))return self(self,cast->getOperand(0));
    SmallVector<Value *,4> alternatives;
    if(auto *phi=dyn_cast<PHINode>(value))append_range(alternatives,phi->incoming_values());
    else if(auto *select=dyn_cast<SelectInst>(value))alternatives={select->getTrueValue(),select->getFalseValue()};
    std::optional<WriterOffsets> result;
    for(Value *alternative:alternatives) {
      auto offset=self(self,alternative);if(!offset)return {};
      if(!result)result=offset;
      else {result->low=std::min(result->low,offset->low);result->high=std::max(result->high,offset->high);}
    }
    return result;
  };
  return visit(visit,value);
}
inline std::optional<WriterOffsets> joinedWriterOffsets(llvm::Value *value,
    llvm::Argument &root,const llvm::DataLayout &layout) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active;
  auto visit=[&](auto &&self,Value *value,Value *anchor)->std::optional<WriterOffsets> {
    if(value==anchor)return WriterOffsets{};
    if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
        !active.insert(value).second)return {};
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      auto offset=self(self,gep->getPointerOperand(),anchor);
      if(!offset || !advanceWriterOffsets(*gep,layout,*offset))return {};
      return offset;
    }
    if(auto *cast=dyn_cast<BitCastInst>(value))return self(self,cast->getOperand(0),anchor);
    SmallVector<Value *,4> alternatives;
    if(auto *phi=dyn_cast<PHINode>(value))append_range(alternatives,phi->incoming_values());
    else if(auto *select=dyn_cast<SelectInst>(value))alternatives={select->getTrueValue(),select->getFalseValue()};
    std::optional<WriterOffsets> result;
    for(Value *alternative:alternatives) {
      auto offset=self(self,alternative,anchor);
      if(!offset) {result.reset();break;}
      if(!result)result=offset;
      else {result->low=std::min(result->low,offset->low);result->high=std::max(result->high,offset->high);}
    }
    if(result)return result; // Preserve ordinary acyclic joins, including loop invariants.
    if(auto *phi=dyn_cast<PHINode>(value)) {
      DominatorTree dominators(*root.getParent());LoopInfo loops(dominators);
      auto *loop=loops.getLoopFor(phi->getParent());
      if(loop && loop->getHeader()==phi->getParent()) {
        AssumptionCache assumptions(*root.getParent());
        TargetLibraryInfoImpl library(Triple(root.getParent()->getParent()->getTargetTriple()));
        TargetLibraryInfo target(library);
        ScalarEvolution evolution(*root.getParent(),target,assumptions,dominators,loops);
        unsigned trips=evolution.getSmallConstantMaxTripCount(loop);
        // Keep large symbolic iteration domains on their existing dynamic
        // memory ABI. This conservative analysis bound is not a verifier limit
        // or a source clamp, and must not impose a huge fixed buffer on callers.
        if(!trips || trips>256)return {};
        std::optional<WriterOffsets> initial,steps;
        auto merge=[](std::optional<WriterOffsets> &range,WriterOffsets next) {
          if(!range)range=next;
          else {range->low=std::min(range->low,next.low);range->high=std::max(range->high,next.high);}
        };
        for(unsigned i=0;i<phi->getNumIncomingValues();++i) {
          bool backedge=loop->contains(phi->getIncomingBlock(i));
          auto next=backedge ? writerBackedgeOffsets(phi->getIncomingValue(i),*phi,layout) :
              self(self,phi->getIncomingValue(i),anchor);
          if(!next)return {};
          merge(backedge ? steps : initial,*next);
        }
        if(!initial || !steps)return {};
        int64_t low,high;
        if(__builtin_mul_overflow(std::min(int64_t(0),steps->low),int64_t(trips-1),&low) ||
            __builtin_mul_overflow(std::max(int64_t(0),steps->high),int64_t(trips-1),&high) ||
            __builtin_add_overflow(initial->low,low,&initial->low) ||
            __builtin_add_overflow(initial->high,high,&initial->high))return {};
        return initial;
      }
    }
    return {};
  };
  return visit(visit,value,&root);
}
} // namespace ebpfos
