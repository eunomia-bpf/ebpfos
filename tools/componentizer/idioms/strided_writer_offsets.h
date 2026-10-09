// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "joined_writer_offsets.h"
#include <numeric>

namespace ebpfos {
struct WriterCongruence {
  llvm::Argument *root;
  int64_t constant;
  uint64_t stride;
};
// Enclose offsets as constant + multiples of a stride. This is a property of
// the original GEP coefficients and every PHI/select arm, not an alignment or
// lifetime promise. Keep all source indices, branches and memory operations.
inline std::optional<WriterCongruence> writerCongruence(llvm::Value *address) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active;unsigned remaining=256;
  auto magnitude=[](int64_t value)->uint64_t {
    return value<0 ? uint64_t(0)-uint64_t(value) : uint64_t(value);
  };
  auto visit=[&](auto &&self,Value *value)->std::optional<WriterCongruence> {
    if(!remaining || !value->getType()->isPointerTy() ||
        value->getType()->getPointerAddressSpace() || !active.insert(value).second)return {};
    --remaining;
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(auto *argument=dyn_cast<Argument>(value))return WriterCongruence{argument,0,0};
    if(auto *cast=dyn_cast<BitCastInst>(value))return self(self,cast->getOperand(0));
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      const auto &layout=gep->getModule()->getDataLayout();
      if(layout.getIndexSizeInBits(0)!=64)return {};
      auto base=self(self,gep->getPointerOperand());
      MapVector<Value *,APInt> indices;APInt constant(64,0);
      if(!base || !gep->collectOffset(layout,64,indices,constant) ||
          __builtin_add_overflow(base->constant,constant.getSExtValue(),&base->constant))return {};
      for(auto &[index,scale]:indices)
        base->stride=std::gcd(base->stride,magnitude(scale.getSExtValue()));
      return base;
    }
    SmallVector<Value *,4> choices;
    if(auto *choice=dyn_cast<SelectInst>(value))
      choices={choice->getTrueValue(),choice->getFalseValue()};
    else if(auto *phi=dyn_cast<PHINode>(value))append_range(choices,phi->incoming_values());
    else return {};
    std::optional<WriterCongruence> joined;
    for(Value *choice:choices) {
      auto next=self(self,choice);
      if(!next || (joined && joined->root!=next->root))return {};
      if(!joined)joined=next;
      else {
        int64_t difference;
        if(__builtin_sub_overflow(next->constant,joined->constant,&difference))return {};
        joined->stride=std::gcd(std::gcd(joined->stride,next->stride),magnitude(difference));
      }
    }
    return joined;
  };
  return visit(visit,address);
}
// Check every possible address in the bounded congruence class, including
// over-approximated combinations of indices. Gaps between array elements do
// not become writable. The stock verifier still checks the real indices and
// actual allocation at every access/call. Compiler scan limits are only
// conservative exclusions; no verifier limit or runtime bound changes.
template<class Check>
inline bool stridedWriterOffsets(WriterOffsets range,WriterCongruence congruence,
                                  int64_t rootOffset,Check check) {
  if(range.low<0 || range.high<range.low)return false;
  int64_t constant;
  if(__builtin_add_overflow(congruence.constant,rootOffset,&constant))return false;
  if(!congruence.stride)return range.low==range.high && range.low==constant && check(uint64_t(constant));
  __int128 delta=(__int128(constant)-range.low)%congruence.stride;
  if(delta<0)delta+=congruence.stride;
  __int128 first=__int128(range.low)+delta;
  if(first>range.high)return false;
  uint64_t count=uint64_t((__int128(range.high)-first)/congruence.stride)+1;
  if(count>256)return false;
  for(uint64_t i=0;i<count;++i)
    if(!check(uint64_t(first+__int128(i)*congruence.stride)))return false;
  return true;
}
} // namespace ebpfos
