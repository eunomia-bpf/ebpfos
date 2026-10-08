// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "bounded_writer_offsets.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <optional>

namespace ebpfos {
struct JoinedWriterOffsets {
  llvm::Argument *root;
  WriterOffsets offsets;
};
// Acyclic PHI/select addresses retain every alternative's source object and
// byte range. No NULL arm, other argument, loaded pointer or integer address
// can acquire a writer capability. Source branches, accesses and bounds stay
// unchanged; the caller and the stock verifier still prove the full extent.
inline std::optional<JoinedWriterOffsets> joinedWriterOffsets(llvm::Value *value) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active;
  unsigned remaining=256;
  auto visit=[&](auto &&self,Value *value)->std::optional<JoinedWriterOffsets> {
    if(!remaining || !value->getType()->isPointerTy() ||
        value->getType()->getPointerAddressSpace() || !active.insert(value).second)return {};
    --remaining;
    struct Pop { SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    if(auto *argument=dyn_cast<Argument>(value))return JoinedWriterOffsets{argument,{}};
    if(auto *cast=dyn_cast<BitCastInst>(value))return self(self,cast->getOperand(0));
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      auto base=self(self,gep->getPointerOperand());
      if(!base || !advanceWriterOffsets(*gep,gep->getModule()->getDataLayout(),base->offsets))return {};
      return base;
    }
    SmallVector<Value *,4> alternatives;
    if(auto *select=dyn_cast<SelectInst>(value))
      alternatives={select->getTrueValue(),select->getFalseValue()};
    else if(auto *phi=dyn_cast<PHINode>(value))
      append_range(alternatives,phi->incoming_values());
    else return {};
    std::optional<JoinedWriterOffsets> result;
    for(auto *alternative:alternatives) {
      auto next=self(self,alternative);
      if(!next || (result && result->root!=next->root))return {};
      if(!result)result=next;
      else {
        result->offsets.low=std::min(result->offsets.low,next->offsets.low);
        result->offsets.high=std::max(result->offsets.high,next->offsets.high);
      }
    }
    return result;
  };
  return visit(visit,value);
}
} // namespace ebpfos
