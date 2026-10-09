// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// Integral GEP addresses are base + byte offset modulo the pointer width.
// Cancel an identical SSA base, including acyclic PHI/select offsets. This
// supplies no object bounds or pointer authority; all memory uses stay intact.
struct PointerDifferenceOffsets {
  const llvm::DataLayout &layout;
  llvm::DenseMap<llvm::Value *,llvm::Value *> roots,offsets;
  llvm::SmallPtrSet<llvm::Value *,32> active;
  explicit PointerDifferenceOffsets(const llvm::DataLayout &layout):layout(layout){}
  llvm::Value *root(llvm::Value *value) {
    using namespace llvm;
    auto *type=dyn_cast<PointerType>(value->getType());
    if(!type || type->getAddressSpace() || layout.isNonIntegralPointerType(type) ||
        layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64)return nullptr;
    if(auto found=roots.find(value);found!=roots.end())return found->second;
    if(!active.insert(value).second)return nullptr;
    Value *base=value;
    if(auto *gep=dyn_cast<GEPOperator>(value)) {
      MapVector<Value *,APInt> indices;APInt constant(64,0);
      base=gep->collectOffset(layout,64,indices,constant) ? root(gep->getPointerOperand()) : nullptr;
    } else if(auto *cast=dyn_cast<BitCastOperator>(value))base=root(cast->getOperand(0));
    else {
      SmallVector<Value *,4> alternatives;
      if(auto *phi=dyn_cast<PHINode>(value))append_range(alternatives,phi->incoming_values());
      else if(auto *select=dyn_cast<SelectInst>(value))alternatives={select->getTrueValue(),select->getFalseValue()};
      if(isa<PHINode>(value) || isa<SelectInst>(value)) {
        base=nullptr;
        for(Value *alternative:alternatives) {
          Value *next=root(alternative);
          if(!next || (base && base!=next)){base=nullptr;break;}
          base=next;
        }
      }
    }
    active.erase(value);roots[value]=base;return base;
  }
  bool matches(llvm::BinaryOperator &difference) {
    using namespace llvm;
    if(difference.getOpcode()!=Instruction::Sub || !difference.getType()->isIntegerTy(64))return false;
    auto *left=dyn_cast<PtrToIntOperator>(difference.getOperand(0));
    auto *right=dyn_cast<PtrToIntOperator>(difference.getOperand(1));
    if(!left || !right)return false;
    Value *base=root(left->getPointerOperand());
    return base && base==root(right->getPointerOperand());
  }
  llvm::Value *emit(llvm::Value *value,llvm::Instruction &site) {
    using namespace llvm;
    if(auto found=offsets.find(value);found!=offsets.end())return found->second;
    if(roots.lookup(value)==value)return ConstantInt::get(Type::getInt64Ty(value->getContext()),0);
    auto *instruction=dyn_cast<Instruction>(value);
    IRBuilder<> builder(instruction ? instruction : &site);
    if(instruction)builder.SetCurrentDebugLocation(instruction->getDebugLoc());
    Value *result=nullptr;
    if(auto *gep=dyn_cast<GEPOperator>(value)) {
      MapVector<Value *,APInt> indices;APInt constant(64,0);
      bool valid=gep->collectOffset(layout,64,indices,constant);assert(valid);
      result=builder.CreateAdd(emit(gep->getPointerOperand(),site),ConstantInt::get(value->getContext(),constant),"object.byte.offset");
      for(auto &[index,scale]:indices)
        result=builder.CreateAdd(result,builder.CreateMul(builder.CreateSExtOrTrunc(index,builder.getInt64Ty()),
            ConstantInt::get(value->getContext(),scale)),"object.byte.offset");
    } else if(auto *cast=dyn_cast<BitCastOperator>(value))result=emit(cast->getOperand(0),site);
    else if(auto *phi=dyn_cast<PHINode>(value)) {
      auto *offset=builder.CreatePHI(builder.getInt64Ty(),phi->getNumIncomingValues(),"object.byte.offset");
      result=offset;
      for(unsigned i=0;i<phi->getNumIncomingValues();++i)
        offset->addIncoming(emit(phi->getIncomingValue(i),site),phi->getIncomingBlock(i));
    } else {
      auto *select=llvm::cast<SelectInst>(value);
      result=builder.CreateSelect(select->getCondition(),emit(select->getTrueValue(),site),
          emit(select->getFalseValue(),site),"object.byte.offset");
    }
    offsets[value]=result;return result;
  }
};
inline bool sameObjectPointerDifference(llvm::BinaryOperator &difference) {
  PointerDifferenceOffsets graph{difference.getModule()->getDataLayout()};return graph.matches(difference);
}
inline unsigned lowerSameObjectPointerDifferences(llvm::Module &module) {
  using namespace llvm;
  unsigned count=0;
  for(Function &function:module) {
    SmallVector<BinaryOperator *,16> sites;
    SmallVector<WeakTrackingVH,16> dead;
    for(Instruction &instruction:instructions(function))
      if(auto *binary=dyn_cast<BinaryOperator>(&instruction);binary &&
          binary->getOpcode()==Instruction::Sub && isa<PtrToIntOperator>(binary->getOperand(0)) &&
          isa<PtrToIntOperator>(binary->getOperand(1)))sites.push_back(binary);
    for(auto *site:sites) {
      PointerDifferenceOffsets graph{module.getDataLayout()};if(!graph.matches(*site))continue;
      auto *left=cast<PtrToIntOperator>(site->getOperand(0));auto *right=cast<PtrToIntOperator>(site->getOperand(1));
      IRBuilder<> builder(site);builder.SetCurrentDebugLocation(site->getDebugLoc());
      Value *offset=builder.CreateSub(graph.emit(left->getPointerOperand(),*site),
          graph.emit(right->getPointerOperand(),*site),"object.byte.distance");
      // Do not transplant address-arithmetic poison flags to offset arithmetic.
      site->replaceAllUsesWith(offset);site->eraseFromParent();
      if(isa<Instruction>(left))dead.push_back(left);
      if(left!=right && isa<Instruction>(right))dead.push_back(right);
      ++count;
    }
    for(auto &handle:dead) {
      Value *value=handle;
      if(auto *cast=dyn_cast_or_null<Instruction>(value))RecursivelyDeleteTriviallyDeadInstructions(cast);
    }
  }
  return count;
}
} // namespace ebpfos
