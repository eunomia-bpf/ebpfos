// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "bounded_writer_offsets.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <optional>

namespace ebpfos {
using WriterArgumentRanges=llvm::DenseMap<llvm::Argument *,WriterOffsets>;
// Preserve every original source object of an acyclic address choice. The
// consumer must separately establish compatible layouts and close every
// argument's use graph. No nullable arm, loaded pointer or integer address can
// supply a writable object through a join.
inline std::optional<WriterArgumentRanges> joinedWriterArguments(llvm::Value *address) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active;unsigned remaining=256;
  auto visit=[&](auto &&self,Value *value)->std::optional<WriterArgumentRanges> {
    if(!remaining || !value->getType()->isPointerTy() ||
        value->getType()->getPointerAddressSpace() || !active.insert(value).second)return {};
    --remaining;
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(auto *argument=dyn_cast<Argument>(value))return WriterArgumentRanges{{argument,{}}};
    if(auto *cast=dyn_cast<BitCastInst>(value))return self(self,cast->getOperand(0));
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      auto bases=self(self,gep->getPointerOperand());if(!bases)return {};
      for(auto &[root,range]:*bases)
        if(!advanceWriterOffsets(*gep,gep->getModule()->getDataLayout(),range))return {};
      return bases;
    }
    SmallVector<Value *,4> choices;
    if(auto *choice=dyn_cast<SelectInst>(value))
      choices={choice->getTrueValue(),choice->getFalseValue()};
    else if(auto *phi=dyn_cast<PHINode>(value))append_range(choices,phi->incoming_values());
    else return {};
    if(choices.empty())return {};
    WriterArgumentRanges ranges;
    for(Value *choice:choices) {
      auto next=self(self,choice);if(!next)return {};
      for(auto [root,range]:*next) {
        auto [found,inserted]=ranges.try_emplace(root,range);
        if(!inserted) {
          found->second.low=std::min(found->second.low,range.low);
          found->second.high=std::max(found->second.high,range.high);
        }
      }
    }
    return ranges;
  };
  return visit(visit,address);
}
} // namespace ebpfos
