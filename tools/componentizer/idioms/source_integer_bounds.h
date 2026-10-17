// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicsBPF.h"
#include "llvm/ADT/ScopeExit.h"
#include <algorithm>
#include <cstdint>
#include <optional>

namespace ebpfos {
// Product of per-byte upper bounds. A bytewise writer can mix bytes from
// different whole values; their largest integer alone need not bound that
// intermediate state. Exact constants retain their individual byte bounds.
inline uint64_t unsignedByteMaximum(uint64_t maximum) {
  uint64_t result=0;
  for(unsigned shift=0;shift<64;shift+=8)
    result|=std::min(uint64_t(255),maximum>>shift)<<shift;
  return result;
}
inline uint64_t bytewiseMaximumJoin(uint64_t first,uint64_t second) {
  uint64_t result=0;
  for(unsigned shift=0;shift<64;shift+=8)
    result|=std::max((first>>shift)&255,(second>>shift)&255)<<shift;
  return result;
}
// Evidence for an actual new stored value. No optimizer assumptions, range
// metadata, incoming nonnull contracts or guessed allocation sizes participate.
// A source branch constrains the exact SSA value on its dominating edge only.
struct SourceIntegerBound { uint64_t maximum; bool guarded; };
inline llvm::ConstantRange sourceGuardRange(llvm::Value *condition,bool taken,
    llvm::Value *value,llvm::ConstantRange range,unsigned depth=0) {
  using namespace llvm;
  if(depth>16)return range;
  if(auto *call=dyn_cast<CallInst>(condition);call &&
      call->getIntrinsicID()==Intrinsic::bpf_passthrough && call->arg_size()==2 &&
      call->getArgOperand(1)->getType()->isIntegerTy(1))
    return sourceGuardRange(call->getArgOperand(1),taken,value,range,depth+1);
  if(auto *binary=dyn_cast<BinaryOperator>(condition);binary && binary->getType()->isIntegerTy(1)) {
    if((binary->getOpcode()==Instruction::And && taken) ||
       (binary->getOpcode()==Instruction::Or && !taken)) {
      range=sourceGuardRange(binary->getOperand(0),taken,value,range,depth+1);
      return sourceGuardRange(binary->getOperand(1),taken,value,range,depth+1);
    }
    if(binary->getOpcode()==Instruction::Xor)
      for(unsigned i=0;i<2;++i)
        if(auto *constant=dyn_cast<ConstantInt>(binary->getOperand(i)))
          return sourceGuardRange(binary->getOperand(1-i),taken!=constant->isOne(),value,range,depth+1);
  }
  auto *compare=dyn_cast<ICmpInst>(condition);
  if(!compare)return range;
  Value *other=nullptr;auto predicate=compare->getPredicate();
  if(compare->getOperand(0)==value)other=compare->getOperand(1);
  else if(compare->getOperand(1)==value){other=compare->getOperand(0);predicate=CmpInst::getSwappedPredicate(predicate);}
  auto *constant=dyn_cast_or_null<ConstantInt>(other);
  if(!constant)return range;
  if(!taken)predicate=CmpInst::getInversePredicate(predicate);
  return range.intersectWith(ConstantRange::makeExactICmpRegion(predicate,constant->getValue()));
}
inline std::optional<SourceIntegerBound> sourceIntegerBound(llvm::Value *value,
    llvm::Instruction &use,llvm::DominatorTree &tree,
    llvm::SmallPtrSetImpl<llvm::Value *> &active) {
  using namespace llvm;
  if(!value || !value->getType()->isIntegerTy() ||
      value->getType()->getIntegerBitWidth()>64 || isa<UndefValue>(value) ||
      isa<PoisonValue>(value) || !tree.isReachableFromEntry(use.getParent()))return {};
  unsigned width=value->getType()->getIntegerBitWidth();
  if(auto *constant=dyn_cast<ConstantInt>(value))
    return SourceIntegerBound{constant->getZExtValue(),false};
  if(!active.insert(value).second)return {};
  auto done=make_scope_exit([&]{active.erase(value);});
  uint64_t maximum=width==64?UINT64_MAX:(uint64_t(1)<<width)-1;
  bool guarded=false;
  if(auto *cast=dyn_cast<ZExtInst>(value)) {
    auto bound=sourceIntegerBound(cast->getOperand(0),use,tree,active);
    if(bound){maximum=std::min(maximum,bound->maximum);guarded=bound->guarded;}
  }
  if(auto *binary=dyn_cast<BinaryOperator>(value)) {
    if(binary->getOpcode()==Instruction::And)
      for(Value *operand:binary->operands())
        if(auto *mask=dyn_cast<ConstantInt>(operand))maximum=std::min(maximum,mask->getZExtValue());
    if(auto *constant=dyn_cast<ConstantInt>(binary->getOperand(1))) {
      auto count=constant->getZExtValue();
      if(binary->getOpcode()==Instruction::URem && count)maximum=std::min(maximum,count-1);
      if(binary->getOpcode()==Instruction::LShr && count && count<width)
        maximum=std::min(maximum,(width==64?UINT64_MAX:(uint64_t(1)<<width)-1)>>count);
    }
  }
  if(auto *select=dyn_cast<SelectInst>(value)) {
    auto left=sourceIntegerBound(select->getTrueValue(),use,tree,active);
    auto right=sourceIntegerBound(select->getFalseValue(),use,tree,active);
    if(left && right) {
      maximum=std::min(maximum,std::max(left->maximum,right->maximum));
      guarded=left->guarded||right->guarded;
    }
  } else if(auto *join=dyn_cast<PHINode>(value)) {
    uint64_t joined=0;bool closed=true,joinGuarded=false;
    for(unsigned i=0;i<join->getNumIncomingValues();++i) {
      // Each incoming value is observed on its own predecessor, never under
      // a condition that holds only after a different PHI edge was selected.
      auto bound=sourceIntegerBound(join->getIncomingValue(i),
          *join->getIncomingBlock(i)->getTerminator(),tree,active);
      if(!bound){closed=false;break;}
      joined=std::max(joined,bound->maximum);joinGuarded|=bound->guarded;
    }
    if(closed){maximum=std::min(maximum,joined);guarded=joinGuarded;}
  }
  ConstantRange range(width,true);
  if(maximum!=(width==64?UINT64_MAX:(uint64_t(1)<<width)-1))
    range=ConstantRange(APInt(width,0),APInt(width,maximum)+1);
  for(auto *node=tree.getNode(use.getParent());node;node=node->getIDom()) {
    auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
    if(!branch || !branch->isConditional() || branch->getSuccessor(0)==branch->getSuccessor(1))continue;
    bool yes=tree.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(0)),use.getParent());
    bool no=tree.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(1)),use.getParent());
    if(yes==no)continue;
    auto narrowed=sourceGuardRange(branch->getCondition(),yes,value,range);
    if(narrowed.isEmptySet())return {}; // Dead source edge supplies no writer.
    if(narrowed.getUnsignedMax().ult(range.getUnsignedMax()))guarded=true;
    range=narrowed;
  }
  maximum=range.getUnsignedMax().getZExtValue();
  if(width==64 && maximum==UINT64_MAX)return {};
  return SourceIntegerBound{maximum,guarded};
}
} // namespace ebpfos
