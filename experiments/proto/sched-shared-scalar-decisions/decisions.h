// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Dominators.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/ADT/SmallVector.h>
namespace scalar_decisions {
using namespace llvm;
inline bool integerWord(Type *type){return type->isIntegerTy(32)||type->isIntegerTy(64);}
// Choose only independent scalar selections whose inputs already dominate
// the first selection. No computation/effect is moved into a branch arm.
inline bool eligible(SelectInst *a,SelectInst *b,DominatorTree &dt){
 if(a->getParent()!=b->getParent()||!a->comesBefore(b)||
    !integerWord(a->getType())||!integerWord(b->getType())||
    a->getCondition()!=b->getCondition()||
    !isa<ICmpInst>(a->getCondition()))return false;
 for(Value *v:{a->getTrueValue(),a->getFalseValue(),b->getTrueValue(),b->getFalseValue()})
  if(auto *i=dyn_cast<Instruction>(v))if(!dt.dominates(i,a))return false;
 for(auto *i=a->getNextNode();i!=b;i=i->getNextNode())
  if(!isa<DbgInfoIntrinsic>(i)&&(i->mayHaveSideEffects()||i->mayReadOrWriteMemory()))return false;
 return true;
}
inline void resolve(SelectInst *a,SelectInst *b){
 auto *head=a->getParent();auto *function=head->getParent();
 auto *join=head->splitBasicBlock(a,"scalar.results");
 auto *yes=BasicBlock::Create(function->getContext(),"scalar.true",function,join);
 auto *no=BasicBlock::Create(function->getContext(),"scalar.false",function,join);
 head->getTerminator()->eraseFromParent();IRBuilder<> ir(head);ir.SetCurrentDebugLocation(a->getDebugLoc());
 // A select on poison is not immediate UB; a branch is. Freeze the one
 // decision to refine undefined choices without introducing branch UB.
 ir.CreateCondBr(ir.CreateFreeze(a->getCondition(),"scalar.decision"),yes,no);
 BranchInst::Create(join,yes);BranchInst::Create(join,no);
 for(auto *selection:{a,b}){
  auto *phi=PHINode::Create(selection->getType(),2,"scalar.selected",&join->front());
  phi->addIncoming(selection->getTrueValue(),yes);phi->addIncoming(selection->getFalseValue(),no);
  phi->copyMetadata(*selection);phi->setMetadata(LLVMContext::MD_prof,nullptr);phi->setDebugLoc(selection->getDebugLoc());
  selection->replaceAllUsesWith(phi);selection->eraseFromParent();
 }
}
inline unsigned run(Function &function){
 unsigned count=0;bool again=true;
 while(again){
  again=false;DominatorTree dt(function);
  for(auto &block:function){
   if(block.isEHPad())continue;SmallVector<SelectInst*,8> selections;
   for(auto &i:block)if(auto *s=dyn_cast<SelectInst>(&i))selections.push_back(s);
   SelectInst *a=nullptr,*b=nullptr;
   for(unsigned i=0;i<selections.size()&&!a;++i)for(unsigned j=i+1;j<selections.size();++j)
    if(eligible(selections[i],selections[j],dt)){a=selections[i];b=selections[j];break;}
   if(!a)continue;resolve(a,b);++count;again=true;break;
  }
 }
 return count;
}
}
