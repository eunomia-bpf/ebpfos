// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/Instructions.h"
#include "../idioms/bounded_writer_offsets.h"
#include <optional>

namespace writer_diagnostic {
// Enumerate fixed alternatives and bounded induction offsets for observations. This
// describes the diagnostic's private input domain, not a production contract.
// Cyclic, NULL, integer and loaded addresses remain unsupported. Keep roots
// separate when a diagnostic observes several independently owned objects.
struct Addresses {llvm::Argument *root;llvm::SmallVector<int64_t,4> offsets;};
// Compare linear source GEP expressions for diagnostic link identities.
// The same index coefficients cancel; this is never a producer contract.
inline std::optional<int64_t> addressDelta(llvm::Value *source,llvm::Value *target) {
  using namespace llvm;
  struct Expression {Value *root;MapVector<Value *,APInt> indices;APInt offset{64,0};};
  auto expression=[](Value *value)->std::optional<Expression> {
    Expression result{nullptr};SmallPtrSet<Value *,32> seen;
    while(seen.insert(value).second) {
      if(auto *argument=dyn_cast<Argument>(value)) {result.root=argument;return result;}
      if(auto *cast=dyn_cast<BitCastInst>(value)) {value=cast->getOperand(0);continue;}
      auto *gep=dyn_cast<GetElementPtrInst>(value);
      if(!gep || gep->getPointerAddressSpace() ||
          gep->getModule()->getDataLayout().getIndexSizeInBits(0)!=64)return {};
      MapVector<Value *,APInt> indices;APInt offset(64,0);
      if(!gep->collectOffset(gep->getModule()->getDataLayout(),64,indices,offset))return {};
      result.offset+=offset;
      for(auto &[index,scale]:indices) {
        auto [found,inserted]=result.indices.try_emplace(index,scale);
        if(!inserted)found->second+=scale;
      }
      value=gep->getPointerOperand();
    }
    return {};
  };
  auto from=expression(source),to=expression(target);
  if(!from || !to || from->root!=to->root)return {};
  for(auto &[index,scale]:from->indices) {
    auto found=to->indices.find(index);
    if(found==to->indices.end() ? !scale.isZero() : scale!=found->second)return {};
  }
  for(auto &[index,scale]:to->indices) {
    auto found=from->indices.find(index);
    if(found==from->indices.end() ? !scale.isZero() : scale!=found->second)return {};
  }
  return (from->offset-to->offset).getSExtValue();
}
inline std::optional<Addresses> fixedAddresses(llvm::Value *value,
                                             llvm::Argument *wanted=nullptr) {
  using namespace llvm;
  using Objects=DenseMap<Argument *,SmallVector<int64_t,4>>;
  SmallPtrSet<Value *,32> active;unsigned remaining=256;
  auto visit=[&](auto &&self,Value *value)->std::optional<Objects> {
    if(!remaining || !value->getType()->isPointerTy() ||
        value->getType()->getPointerAddressSpace() || !active.insert(value).second)return {};
    --remaining;
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(auto *argument=dyn_cast<Argument>(value))return Objects{{argument,{0}}};
    if(auto *cast=dyn_cast<BitCastInst>(value))return self(self,cast->getOperand(0));
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      auto base=self(self,gep->getPointerOperand());
      const auto &layout=gep->getModule()->getDataLayout();
      APInt displacement(layout.getIndexSizeInBits(0),0);
      if(!base || layout.getIndexSizeInBits(0)!=64)return {};
      MapVector<Value *,APInt> indices;
      if(!gep->collectOffset(layout,64,indices,displacement))return {};
      for(auto &[root,offsets]:*base)for(auto &offset:offsets)
        if(__builtin_add_overflow(offset,displacement.getSExtValue(),&offset))return {};
      for(auto &[index,scale]:indices) {
        if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return {};
        auto range=ebpfos::writerIndexRange(index,*gep);
        if(range.isEmptySet() || range.isFullSet())return {};
        int64_t low=range.getSignedMin().getSExtValue(),high=range.getSignedMax().getSExtValue();
        if(low>high || __int128(high)-low>=256)return {};
        for(auto &[root,priorOffsets]:*base) {
          SmallVector<int64_t,4> offsets;
          for(int64_t step=low;;++step) {
            int64_t delta;
            if(__builtin_mul_overflow(step,scale.getSExtValue(),&delta))return {};
            for(int64_t prior:priorOffsets) {
              int64_t next;
              if(__builtin_add_overflow(prior,delta,&next))return {};
              if(!is_contained(offsets,next))offsets.push_back(next);
              if(offsets.size()>256)return {};
            }
            if(step==high)break;
          }
          priorOffsets=std::move(offsets);
        }
      }
      return base;
    }
    SmallVector<Value *,4> alternatives;
    if(auto *select=dyn_cast<SelectInst>(value))
      alternatives={select->getTrueValue(),select->getFalseValue()};
    else if(auto *phi=dyn_cast<PHINode>(value))append_range(alternatives,phi->incoming_values());
    else return {};
    Objects result;
    for(auto *alternative:alternatives) {
      auto next=self(self,alternative);
      if(!next)return {};
      for(auto &[root,offsets]:*next)for(auto offset:offsets) {
        auto &joined=result[root];
        if(!is_contained(joined,offset))joined.push_back(offset);
        if(joined.size()>256)return {};
      }
    }
    return result;
  };
  auto objects=visit(visit,value);
  if(!objects || objects->empty() || (!wanted && objects->size()!=1))return {};
  auto found=wanted ? objects->find(wanted) : objects->begin();
  if(found==objects->end())return {};
  return Addresses{found->first,std::move(found->second)};
}
} // namespace writer_diagnostic
