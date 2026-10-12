// SPDX-License-Identifier: GPL-2.0-only
// Source progress for a carried bitmap that clears its selected low bit.
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include <map>

namespace ebpfos::bitmap_word_detail {
using namespace llvm;
struct Choice { Value *word; bool zeroWhenOne; };
inline bool integer(Value *value, uint64_t wanted) {
  auto *constant=dyn_cast<ConstantInt>(value);
  return constant && constant->getValue()==wanted;
}
inline bool lowTest(Value *condition,unsigned step,Choice &choice) {
  auto *compare=dyn_cast<ICmpInst>(condition);
  if (!compare || !compare->isEquality()) return false;
  Value *masked=compare->getOperand(0),*zero=compare->getOperand(1);
  if (integer(masked,0)) std::swap(masked,zero);
  auto *operation=dyn_cast<BinaryOperator>(masked);
  if (!integer(zero,0) || !operation || operation->getOpcode()!=Instruction::And) return false;
  Value *word=operation->getOperand(0),*mask=operation->getOperand(1);
  if (isa<ConstantInt>(word)) std::swap(word,mask);
  auto *constant=dyn_cast<ConstantInt>(mask);
  if (!constant || constant->getValue()!=APInt::getLowBitsSet(
      operation->getType()->getIntegerBitWidth(),step)) return false;
  choice={word,compare->getPredicate()==CmpInst::ICMP_EQ};return true;
}
inline Value *lane(Value *vector,unsigned index) {
  SmallPtrSet<Value *,16> seen;
  while (seen.insert(vector).second) {
    auto *insert=dyn_cast<InsertElementInst>(vector);
    auto *position=insert?dyn_cast<ConstantInt>(insert->getOperand(2)):nullptr;
    if (!position) return nullptr;
    if (position->getValue()==index) return insert->getOperand(1);
    vector=insert->getOperand(0);
  }
  return nullptr;
}
inline bool addChoice(Value *condition,ConstantInt *yes,ConstantInt *no,
                      unsigned width,std::map<unsigned,Choice> &choices) {
  bool inverted=false;
  if (yes && yes->isZero()) {std::swap(yes,no);inverted=true;}
  if (!yes || !no || !no->isZero() || !yes->getValue().isPowerOf2() ||
      yes->getValue().getActiveBits()>7) return false;
  unsigned step=yes->getZExtValue();Choice choice{};
  if (!step || step>=width || !lowTest(condition,step,choice) || choices.count(step)) return false;
  choice.zeroWhenOne^=inverted;choices[step]=choice;return true;
}
// Sum/OR of distinct power-of-two predicates has no carry or overflow.
// Each vector lane must be defined and checked just like a scalar term.
inline bool collect(Value *value,unsigned width,std::map<unsigned,Choice> &choices,
                    SmallPtrSetImpl<Value *> &active) {
  if (!active.insert(value).second) return false;
  bool result=false;
  if (integer(value,0)) result=true;
  else if (auto *select=dyn_cast<SelectInst>(value))
    result=addChoice(select->getCondition(),dyn_cast<ConstantInt>(select->getTrueValue()),
        dyn_cast<ConstantInt>(select->getFalseValue()),width,choices);
  else if (auto *operation=dyn_cast<BinaryOperator>(value)) {
    if (operation->getOpcode()==Instruction::Add || operation->getOpcode()==Instruction::Or)
      result=collect(operation->getOperand(0),width,choices,active) &&
             collect(operation->getOperand(1),width,choices,active);
    else if (operation->getOpcode()==Instruction::And && !choices.count(1)) {
      Value *word=operation->getOperand(0),*mask=operation->getOperand(1);
      if (integer(word,1)) std::swap(word,mask);
      if (integer(mask,1)) {choices[1]={word,false};result=true;}
    }
  } else if (auto *reduce=dyn_cast<IntrinsicInst>(value);
             reduce && reduce->getIntrinsicID()==Intrinsic::vector_reduce_or) {
    auto *select=dyn_cast<SelectInst>(reduce->getArgOperand(0));
    auto *type=select?dyn_cast<FixedVectorType>(select->getType()):nullptr;
    auto *yes=select?dyn_cast<Constant>(select->getTrueValue()):nullptr;
    auto *no=select?dyn_cast<Constant>(select->getFalseValue()):nullptr;
    result=type && yes && no && type->getNumElements()<=6;
    if (result) for (unsigned i=0;i<type->getNumElements();++i) {
      Value *condition=lane(select->getCondition(),i);
      auto *left=dyn_cast_or_null<ConstantInt>(yes->getAggregateElement(i));
      auto *right=dyn_cast_or_null<ConstantInt>(no->getAggregateElement(i));
      if (!condition || !addChoice(condition,left,right,width,choices)) {result=false;break;}
    }
  }
  active.erase(value);return result;
}
inline bool shiftedChoice(Value *next,Value *previous,unsigned step) {
  auto *select=dyn_cast<SelectInst>(next);Choice condition{};
  if (!select || !lowTest(select->getCondition(),step,condition) || condition.word!=previous) return false;
  Value *shifted=condition.zeroWhenOne?select->getTrueValue():select->getFalseValue();
  Value *same=condition.zeroWhenOne?select->getFalseValue():select->getTrueValue();
  auto *shift=dyn_cast<BinaryOperator>(shifted);
  return same==previous && shift && shift->getOpcode()==Instruction::LShr &&
      shift->getOperand(0)==previous && integer(shift->getOperand(1),step);
}
// Recognize the complete binary low-bit search, including its optimized
// vector sum and complemented last bit. Matching tests and successive word
// choices proves the selected index, rather than trusting an annotation.
inline bool scan(Value *index,Value *word,uint64_t invert=0) {
  unsigned width=word->getType()->getIntegerBitWidth();
  if (auto *constant=dyn_cast<ConstantInt>(word))
    if (auto *result=dyn_cast<ConstantInt>(index))
      return !constant->isZero() && (result->getZExtValue()^invert)==constant->getValue().countTrailingZeros();
  if (auto *operation=dyn_cast<BinaryOperator>(index);
      operation && operation->getOpcode()==Instruction::Xor && integer(operation->getOperand(1),1))
    return scan(operation->getOperand(0),word,invert^1);
  if (auto *intrinsic=dyn_cast<IntrinsicInst>(index))
    if (intrinsic->getIntrinsicID()==Intrinsic::cttz)
      return !invert && intrinsic->getArgOperand(0)==word;
  std::map<unsigned,Choice> choices;SmallPtrSet<Value *,16> active;
  if (!collect(index,width,choices,active)) return false;
  Value *previous=nullptr;unsigned previousStep=0,count=0;
  for (unsigned step=width/2;step;step/=2) {
    auto found=choices.find(step);
    if (found==choices.end()) return false;
    Choice choice=found->second;
    if (!(choice.zeroWhenOne^bool(invert&step))) return false;
    if ((!previous && choice.word!=word) ||
        (previous && !shiftedChoice(choice.word,previous,previousStep))) return false;
    previous=choice.word;previousStep=step;++count;
  }
  return choices.size()==count;
}
inline bool pairedIndex(Value *index,PHINode &word,BasicBlock *outside,BasicBlock *latch) {
  uint64_t invert=0;
  if (auto *operation=dyn_cast<BinaryOperator>(index);
      operation && operation->getOpcode()==Instruction::Xor && integer(operation->getOperand(1),1)) {
    invert=1;index=operation->getOperand(0);
  }
  auto *phi=dyn_cast<PHINode>(index);
  if (!phi) return scan(index,&word,invert);
  return phi->getParent()==word.getParent() && phi->getNumIncomingValues()==2 &&
      phi->getBasicBlockIndex(outside)>=0 && phi->getBasicBlockIndex(latch)>=0 &&
      scan(phi->getIncomingValueForBlock(outside),word.getIncomingValueForBlock(outside),invert) &&
      scan(phi->getIncomingValueForBlock(latch),word.getIncomingValueForBlock(latch),invert);
}
inline bool nonzeroEdge(Value *value,BranchInst &branch,unsigned edge) {
  auto *compare=dyn_cast<ICmpInst>(branch.getCondition());
  if (!compare || !compare->isEquality()) return false;
  Value *left=compare->getOperand(0),*right=compare->getOperand(1);
  if (integer(left,0)) std::swap(left,right);
  return left==value && integer(right,0) &&
      (compare->getPredicate()==CmpInst::ICMP_NE)==(edge==0);
}
inline bool nonzeroEntry(Value *initial,BasicBlock *outside,BasicBlock *header,DominatorTree &dominance) {
  if (isa<UndefValue>(initial) || isa<PoisonValue>(initial)) return false;
  if (auto *constant=dyn_cast<ConstantInt>(initial)) return !constant->isZero();
  if (auto *branch=dyn_cast<BranchInst>(outside->getTerminator());
      branch && branch->isConditional() && branch->getSuccessor(0)!=branch->getSuccessor(1))
    for (unsigned edge=0;edge!=2;++edge)
      if (branch->getSuccessor(edge)==header && nonzeroEdge(initial,*branch,edge)) return true;
  for (auto *node=dominance.getNode(outside);node;node=node->getIDom()) {
    auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
    if (!branch || !branch->isConditional() || branch->getSuccessor(0)==branch->getSuccessor(1)) continue;
    for (unsigned edge=0;edge!=2;++edge)
      if (nonzeroEdge(initial,*branch,edge) &&
          dominance.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(edge)),outside)) return true;
  }
  return false;
}
} // namespace ebpfos::bitmap_word_detail

namespace ebpfos {
inline unsigned boundClearedBitmapWords(llvm::Function &function) {
  using namespace llvm;using namespace bitmap_word_detail;
  DominatorTree dominance(function);LoopInfo loops(dominance);unsigned changed=0;
  for (auto *loop:loops.getLoopsInPreorder()) {
    auto *outside=loop->getLoopPredecessor(),*latch=loop->getLoopLatch();
    if (!outside || !latch || !loop->getSubLoops().empty()) continue;
    auto *branch=dyn_cast<BranchInst>(latch->getTerminator());
    if (!branch || !branch->isConditional()) continue;
    unsigned continuation=branch->getSuccessor(0)==loop->getHeader()?0:1;
    if (branch->getSuccessor(continuation)!=loop->getHeader() ||
        loop->contains(branch->getSuccessor(1-continuation))) continue;
    for (auto &word:loop->getHeader()->phis()) {
      auto *type=dyn_cast<IntegerType>(word.getType());
      if (!type || (type->getBitWidth()!=32 && type->getBitWidth()!=64) || word.getNumIncomingValues()!=2) continue;
      Value *initial=word.getIncomingValueForBlock(outside),*next=word.getIncomingValueForBlock(latch);
      if (!nonzeroEntry(initial,outside,loop->getHeader(),dominance) || !nonzeroEdge(next,*branch,continuation)) continue;
      auto *clear=dyn_cast<BinaryOperator>(next);
      if (!clear || clear->getOpcode()!=Instruction::And) continue;
      Value *mask=clear->getOperand(1);
      if (clear->getOperand(0)!=&word) {
        if (clear->getOperand(1)!=&word) continue;
        mask=clear->getOperand(0);
      }
      auto *complement=dyn_cast<BinaryOperator>(mask);
      if (!complement || complement->getOpcode()!=Instruction::Xor) continue;
      Value *bit=complement->getOperand(0);
      auto *ones=dyn_cast<ConstantInt>(complement->getOperand(1));
      if (!ones || !ones->isMinusOne()) continue;
      auto *shift=dyn_cast<BinaryOperator>(bit);
      if (!shift || shift->getOpcode()!=Instruction::Shl || !integer(shift->getOperand(0),1) ||
          !pairedIndex(shift->getOperand(1),word,outside,latch)) continue;
      // The source starts nonzero, clears one of its set bits on every visit,
      // and returns only a nonzero remainder to this header. Population count
      // strictly decreases, so at most width visits can occur. This predicate
      // is redundant; it establishes no index, pointer or lifetime permission.
      IRBuilder<> ir(branch);ir.SetCurrentDebugLocation(branch->getDebugLoc());
      auto *iteration=PHINode::Create(ir.getInt64Ty(),2,"bitmap.word.iteration",&*loop->getHeader()->begin());
      iteration->addIncoming(ir.getInt64(0),outside);
      Value *advanced=ir.CreateAdd(iteration,ir.getInt64(1));iteration->addIncoming(advanced,latch);
      Value *source=branch->getCondition();if (continuation==1) source=ir.CreateNot(source);
      Value *again=ir.CreateAnd(source,ir.CreateICmpULT(advanced,ir.getInt64(type->getBitWidth())));
      if (continuation==1) again=ir.CreateNot(again);
      branch->setCondition(again);++changed;
      errs()<<"bitmap_word_bound "<<function.getName()<<" iterations<="<<type->getBitWidth()<<'\n';break;
    }
  }
  return changed;
}
} // namespace ebpfos
