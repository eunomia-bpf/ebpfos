// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Dominators.h>
#include <llvm/IR/PatternMatch.h>
#include <llvm/ADT/SmallVector.h>
namespace divisor_words {
using namespace llvm;
using namespace llvm::PatternMatch;
struct Plan {Value *whole;BinaryOperator *high,*low;};
inline SmallVector<Plan,4> find(Function &f){
 SmallVector<Plan,4> plans;DominatorTree dt(f);
 for(auto &i:instructions(f)){
  Value *whole=nullptr;if(!i.getType()->isIntegerTy(64)||!match(&i,m_LShr(m_Value(whole),m_SpecificInt(32))))continue;
  auto *high=cast<BinaryOperator>(&i);BinaryOperator *low=nullptr;
  for(auto *u:whole->users())if(auto *b=dyn_cast<BinaryOperator>(u))
   if(b->getParent()==i.getParent()&&match(b,m_c_And(m_Specific(whole),m_SpecificInt(0xffffffffULL)))){low=b;break;}
  if(!low)continue;
  bool divides=false,otherLiveUse=false,highCross=false,lowCross=false;
  for(auto *u:high->users())if(auto *b=dyn_cast<BinaryOperator>(u))
   divides|=b->getOpcode()==Instruction::UDiv&&b->getOperand(1)==high;
  for(auto *u:whole->users())if(auto *b=dyn_cast<BinaryOperator>(u))
   otherLiveUse|=b->getOpcode()==Instruction::Mul&&dt.dominates(high,b)&&dt.dominates(low,b);
  for(auto *u:high->users())if(auto *use=dyn_cast<Instruction>(u))highCross|=use->getParent()!=high->getParent();
  for(auto *u:low->users())if(auto *use=dyn_cast<Instruction>(u))lowCross|=use->getParent()!=low->getParent();
  if(divides&&otherLiveUse&&highCross&&lowCross)plans.push_back({whole,high,low});
 }
 return plans;
}
// Recompute only pure fixed-width extraction at actual cross-block uses.
// The full word already has a later multiplication use. No memory operation,
// call, check, source arithmetic result or extra assumption is introduced.
inline unsigned run(Function &f){
 auto plans=find(f);DominatorTree dt(f);unsigned copies=0;
 for(auto &p:plans)for(auto *extract:{p.high,p.low}){
  SmallVector<Use*,12> uses;for(auto &u:extract->uses())uses.push_back(&u);
  for(auto *u:uses){
   auto *consumer=dyn_cast<Instruction>(u->getUser());if(!consumer||consumer->getParent()==extract->getParent())continue;
   Instruction *at=consumer;
   if(auto *phi=dyn_cast<PHINode>(consumer))at=phi->getIncomingBlock(u->getOperandNo())->getTerminator();
   if(at->getParent()->isEHPad()||!dt.dominates(p.whole,at))continue;
   auto *copy=extract->clone();copy->setName("divisor.word.at.use");copy->setDebugLoc(consumer->getDebugLoc());copy->insertBefore(at);u->set(copy);++copies;
  }
 }
 return copies;
}
}
