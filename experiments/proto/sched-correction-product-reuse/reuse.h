// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/IRBuilder.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Dominators.h>
#include <llvm/IR/PatternMatch.h>
#include <llvm/Transforms/Utils/Local.h>
#include <llvm/ADT/SmallVector.h>
namespace adjacent_products {
using namespace llvm;
using namespace llvm::PatternMatch;
struct Site {BinaryOperator *base,*changed;Value *x,*y;bool increment;};
inline SmallVector<Site,4> find(Function &f){
 SmallVector<Site,4> sites;
 for(auto &i:instructions(f)){
  if(i.getOpcode()!=Instruction::Mul||!i.getType()->isIntegerTy(64))continue;
  auto *changed=cast<BinaryOperator>(&i);
  for(unsigned operand=0;operand!=2;++operand){
   Value *x=nullptr,*y=i.getOperand(1-operand);bool increment=false;
   if(match(i.getOperand(operand),m_c_Add(m_Value(x),m_SpecificInt(-1))))increment=false;
   else if(match(i.getOperand(operand),m_c_Add(m_Value(x),m_SpecificInt(1))))increment=true;
   else if(match(i.getOperand(operand),m_Sub(m_Value(x),m_SpecificInt(1))))increment=false;
   else continue;
   BinaryOperator *base=nullptr;
   for(auto *u:x->users())if(auto *b=dyn_cast<BinaryOperator>(u))
    if(b!=changed&&b->getOpcode()==Instruction::Mul&&match(b,m_c_Mul(m_Specific(x),m_Specific(y)))){base=b;break;}
   if(base){sites.push_back({base,changed,x,y,increment});break;}
  }
 }
 return sites;
}
// (x +/- 1)*y == x*y +/- y modulo 2^64. Speculate only the pure,
// unflagged base multiplication; its operands must already be available.
inline unsigned run(Function &f){
 auto sites=find(f);DominatorTree dt(f);unsigned changed=0;
 // Retain original nodes until all sites have been visited: a base can be
 // shared by several changed products and can itself appear in another site.
 for(auto &s:sites){
  BasicBlock *common=dt.findNearestCommonDominator(s.base->getParent(),s.changed->getParent());if(!common)continue;
  Instruction *at=common->getTerminator();
  if(s.base->getParent()==common)at=s.base;
  if(s.changed->getParent()==common&&(at==common->getTerminator()||s.changed->comesBefore(at)))at=s.changed;
  if(common->isEHPad()||!dt.dominates(s.x,at)||!dt.dominates(s.y,at))continue;
  // Do not copy nuw/nsw: the base product may be speculated onto paths where
  // the old guarded multiplication did not execute, including overflow inputs.
  IRBuilder<> ir(at);ir.SetCurrentDebugLocation(s.base->getDebugLoc());
  // Only y gains an additional use through distribution. Keep its undef
  // choice correlated, unless LLVM already proves it defined at this point.
  Value *y=s.y;
  if(!isGuaranteedNotToBeUndefOrPoison(y,nullptr,at,&dt))
   y=ir.CreateFreeze(y,"adjacent.y");
  auto *product=ir.CreateMul(s.x,y,"adjacent.base.product");
  IRBuilder<> use(s.changed);use.SetCurrentDebugLocation(s.changed->getDebugLoc());
  Value *result=s.increment?use.CreateAdd(product,y,"adjacent.product.increment"):use.CreateSub(product,y,"adjacent.product.decrement");
  s.base->replaceAllUsesWith(product);s.changed->replaceAllUsesWith(result);++changed;
 }
 if(!changed)return 0;
 bool again=true;
 while(again){again=false;for(auto it=inst_begin(f),end=inst_end(f);it!=end;){Instruction *i=&*it++;if(isInstructionTriviallyDead(i)){i->eraseFromParent();again=true;}}}
 return changed;
}
}
