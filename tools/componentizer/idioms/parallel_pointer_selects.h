// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
namespace parallel_pointer_detail {
using namespace llvm;
inline bool basedOn(Value *value,Value *root,unsigned depth=0) {
  if(value==root)return true;
  if(depth==16)return false;
  if(auto *gep=dyn_cast<GetElementPtrInst>(value))return basedOn(gep->getPointerOperand(),root,depth+1);
  if(auto *cast=dyn_cast<CastInst>(value))
    if(cast->getType()->isPointerTy() && cast->getOperand(0)->getType()->isPointerTy())
      return basedOn(cast->getOperand(0),root,depth+1);
  return false;
}
inline bool usedAfter(Value *value,Instruction *call,DominatorTree &dominators) {
  for(auto *user:value->users())if(auto *instruction=dyn_cast<Instruction>(user))
    if(!isa<DbgInfoIntrinsic>(instruction) && instruction!=call && dominators.dominates(call,instruction))return true;
  return false;
}
// BPF's selector can sink one half of a pointer swap past a call, retaining
// its condition and both inputs instead of just the two resolved pointers.
// Resolve the swap once. No load, call, barrier or failure path is moved.
inline bool eligible(SelectInst *first,SelectInst *second,DominatorTree &dominators) {
  if(first->getParent()!=second->getParent() || !first->comesBefore(second) ||
     !first->getCondition()->getType()->isIntegerTy(1) ||
     !first->getType()->isPointerTy() || first->getType()!=second->getType() ||
     first->getCondition()!=second->getCondition() ||
     first->getTrueValue()!=second->getFalseValue() ||
     first->getFalseValue()!=second->getTrueValue() ||
     first->getTrueValue()==first->getFalseValue())return false;
  for(Value *value:{first->getTrueValue(),first->getFalseValue()})
    if(auto *instruction=dyn_cast<Instruction>(value))
      if(!dominators.dominates(instruction,first))return false;
  // Only a call that consumes a resolved pointer and has both results live
  // afterwards establishes the observed register-pressure problem.
  for(auto *instruction=second->getNextNode();instruction;instruction=instruction->getNextNode()) {
    auto *call=dyn_cast<CallInst>(instruction);
    if(!call || call->isInlineAsm() || isa<IntrinsicInst>(call) || call->isMustTailCall())continue;
    bool consumes=false;
    for(auto &argument:call->args())consumes |= basedOn(argument.get(),first)||basedOn(argument.get(),second);
    if(consumes && usedAfter(first,call,dominators) && usedAfter(second,call,dominators))return true;
  }
  return false;
}
inline void resolve(SelectInst *first,SelectInst *second) {
  auto *head=first->getParent();auto *function=head->getParent();
  auto *join=head->splitBasicBlock(first,"resolved.pointers");
  auto *yes=BasicBlock::Create(function->getContext(),"pointer.order.true",function,join);
  auto *no=BasicBlock::Create(function->getContext(),"pointer.order.false",function,join);
  head->getTerminator()->eraseFromParent();IRBuilder<> builder(head);
  builder.SetCurrentDebugLocation(first->getDebugLoc());
  // Branching on poison would introduce immediate UB; freezing only refines
  // the original select's undefined choices and never dereferences a pointer.
  builder.CreateCondBr(builder.CreateFreeze(first->getCondition(),"pointer.order"),yes,no);
  BranchInst::Create(join,yes);BranchInst::Create(join,no);
  for(auto *selection:{first,second}) {
    auto *phi=PHINode::Create(selection->getType(),2,selection->getName()+".resolved",&join->front());
    phi->addIncoming(selection->getTrueValue(),yes);phi->addIncoming(selection->getFalseValue(),no);
    // Preserve source type/field annotations; select branch weights are not
    // PHI metadata. Every original effect and its annotations stay in place.
    phi->copyMetadata(*selection);phi->setMetadata(LLVMContext::MD_prof,nullptr);
    phi->setDebugLoc(selection->getDebugLoc());selection->replaceAllUsesWith(phi);selection->eraseFromParent();
  }
}
} // namespace parallel_pointer_detail
inline unsigned resolveParallelPointerSelections(llvm::Module &module) {
  using namespace llvm;
  if(!Triple(module.getTargetTriple()).isBPF())return 0;
  unsigned changed=0;
  for(auto &function:module) {
    if(function.isDeclaration() || function.hasPersonalityFn())continue;
    bool again=true;
    while(again) {
      again=false;DominatorTree dominators(function);
      for(auto &block:function) {
        if(block.isEHPad())continue;
        SmallVector<SelectInst *,8> selections;
        for(auto &instruction:block)if(auto *select=dyn_cast<SelectInst>(&instruction))
          if(select->getType()->isPointerTy())selections.push_back(select);
        SelectInst *first=nullptr,*second=nullptr;
        for(unsigned i=0;i<selections.size() && !first;++i)
          for(unsigned j=i+1;j<selections.size();++j)
            if(parallel_pointer_detail::eligible(selections[i],selections[j],dominators))
              {first=selections[i];second=selections[j];break;}
        if(!first)continue;
        parallel_pointer_detail::resolve(first,second);++changed;again=true;
        errs()<<"parallel_pointer_selections "<<function.getName()<<'\n';break;
      }
    }
  }
  return changed;
}
} // namespace ebpfos
