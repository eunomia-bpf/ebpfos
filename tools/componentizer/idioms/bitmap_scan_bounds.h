// SPDX-License-Identifier: GPL-2.0-only
// A sparse bitmap cursor advances past the least remaining set bit.
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "bitmap_word_progress.h"

namespace ebpfos {
// For a fixed byte of bits, a counted loop can test one position at a
// time. A hole skips the body and carries the accumulator unchanged.
inline bool countBitmapBits(llvm::Loop &loop,llvm::LoopInfo &loops,llvm::DominatorTree &dt,
                            llvm::PHINode &cursor,llvm::BinaryOperator *shift,
                            llvm::BinaryOperator *filtered,llvm::IntrinsicInst *scan,
                            llvm::BranchInst *branch,unsigned continuation,unsigned bound) {
  using namespace llvm;
  auto *head=loop.getHeader(),*latch=branch->getParent(),*exit=loop.getUniqueExitBlock();
  auto *test=dyn_cast<BranchInst>(head->getTerminator());
  // The verified nonzero path starts at the header. Require the
  // comparison and the count to be the only users of the filtered word.
  auto *cmp=test && test->isConditional()?dyn_cast<ICmpInst>(test->getCondition()):nullptr;
  auto *zero=cmp?dyn_cast<ConstantInt>(cmp->getOperand(1)):nullptr;
  if (!exit || head==latch || !zero || !zero->isZero() || !cmp->isEquality() ||
      cmp->getOperand(0)!=filtered || !cmp->hasOneUse() || !cursor.hasOneUse() ||
      !filtered->hasNUses(2) || !loop.isLCSSAForm(dt))return false;
  unsigned empty=cmp->getPredicate()==ICmpInst::ICMP_EQ?0:1;
  if (test->getSuccessor(empty)!=exit)return false;
  // Only the mask computation may be repeated for absent bits. In
  // particular a fresh load in the header must retain sparse traversal.
  Value *part=shift;
  while (part!=filtered) {
    if (!part->hasOneUse())return false;
    auto *mask=dyn_cast<BinaryOperator>(*part->user_begin());
    if (!mask || mask->getOpcode()!=Instruction::And)return false;
    Value *factor=mask->getOperand(0)==part?mask->getOperand(1):mask->getOperand(0);
    if (!loop.isLoopInvariant(factor))return false;
    part=mask;
  }
  for (auto &inst:*head)
    if (!isa<PHINode,DbgInfoIntrinsic>(inst) && &inst!=test && &inst!=cmp &&
        &inst!=shift && inst.getOpcode()!=Instruction::And)return false;

  // The old empty edge and the body now meet at a common increment.
  // Merge both the next iteration's state and the final exit values.
  auto *step=SplitBlock(latch,branch,&dt,&loops,nullptr,"bitmap.step");
  test->setSuccessor(empty,step);
  IRBuilder<> ir(branch);
  auto *next=ir.CreateAdd(&cursor,ConstantInt::get(cursor.getType(),1));
  auto merge=[&](PHINode &phi,Value *skip) {
    auto *result=PHINode::Create(phi.getType(),2,"bitmap.value",&step->front());
    result->addIncoming(skip,head);
    result->addIncoming(phi.getIncomingValueForBlock(step),latch);
    phi.setIncomingValueForBlock(step,result);
  };
  for (auto &phi:head->phis())
    if (&phi!=&cursor)merge(phi,&phi);
  for (auto &phi:exit->phis())
    merge(phi,phi.removeIncomingValue(head,false));
  cursor.setIncomingValueForBlock(step,next);
  shift->dropPoisonGeneratingFlags();
  shift->setOperand(0,ConstantInt::get(cursor.getType(),1));
  scan->replaceAllUsesWith(&cursor);
  scan->eraseFromParent();
  branch->setCondition(ir.CreateICmp(continuation?ICmpInst::ICMP_UGE:ICmpInst::ICMP_ULT,
                                    next,ConstantInt::get(cursor.getType(),bound)));
  dt.recalculate(*head->getParent());
  return true;
}

inline unsigned boundBitmapScans(llvm::Function &function) {
  using namespace llvm;
  unsigned changed=boundClearedBitmapWords(function);
  DominatorTree dominance(function);LoopInfo loops(dominance);
  for (auto *loop:loops.getLoopsInPreorder()) {
    auto *outside=loop->getLoopPredecessor(),*latch=loop->getLoopLatch();
    if (!outside || !latch || !loop->getSubLoops().empty())continue;
    auto *branch=dyn_cast<BranchInst>(latch->getTerminator());
    if (!branch || !branch->isConditional())continue;
    unsigned continuation=branch->getSuccessor(0)==loop->getHeader()?0:1;
    if (branch->getSuccessor(continuation)!=loop->getHeader() ||
        loop->contains(branch->getSuccessor(1-continuation)))continue;
    auto *comparison=dyn_cast<ICmpInst>(branch->getCondition());
    auto *limit=comparison?dyn_cast<ConstantInt>(comparison->getOperand(1)):nullptr;
    if (!limit || limit->getValue().getActiveBits()>7)continue;
    uint64_t bound=limit->getZExtValue();
    if (comparison->getPredicate()==ICmpInst::ICMP_UGT && continuation==1)++bound;
    else if (comparison->getPredicate()!=ICmpInst::ICMP_ULT || continuation!=0)continue;
    for (auto &cursor:loop->getHeader()->phis()) {
      if (!cursor.getType()->isIntegerTy() || cursor.getNumIncomingValues()!=2)continue;
      auto *initial=dyn_cast<ConstantInt>(cursor.getIncomingValueForBlock(outside));
      Value *next=cursor.getIncomingValueForBlock(latch);
      if (!initial || initial->getValue().uge(bound) || next!=comparison->getOperand(0))continue;
      // Clang can merge a zero-word exit before the latch, carrying the old
      // cursor on that path. A later source zero check excludes that value
      // from the backedge; prove both choices below before adding a bound.
      auto *join=dyn_cast<PHINode>(next);
      unsigned progressing=0;
      if (join) {
        if (join->getNumIncomingValues()!=2)continue;
        if (join->getIncomingValue(0)==&cursor)progressing=1;
        else if (join->getIncomingValue(1)!=&cursor)continue;
        next=join->getIncomingValue(progressing);
      }
      // A source truncation mask may retain the cursor's original C width.
      // Check it against the filtered word's maximum possible set bit below,
      // rather than requiring it to retain every bit of the machine width.
      ConstantInt *cursorMask=nullptr;
      if (auto *mask=dyn_cast<BinaryOperator>(next);mask && mask->getOpcode()==Instruction::And) {
        auto *constant=dyn_cast<ConstantInt>(mask->getOperand(1));
        if (!constant || !constant->getValue().isMask())continue;
        cursorMask=constant;
        next=mask->getOperand(0);
      }
      auto *add=dyn_cast<BinaryOperator>(next);
      auto *one=add?dyn_cast<ConstantInt>(add->getOperand(1)):nullptr;
      auto *scan=add?dyn_cast<IntrinsicInst>(add->getOperand(0)):nullptr;
      if (!one || !one->isOne() || add->getOpcode()!=Instruction::Add ||
          !scan || scan->getIntrinsicID()!=Intrinsic::cttz ||
          scan->getType()!=cursor.getType())continue;
      unsigned bits=cursor.getType()->getIntegerBitWidth();
      if (bits>64 || !bound || bound>bits)continue;
      auto *filtered=dyn_cast<BinaryOperator>(scan->getArgOperand(0));
      if (!filtered || filtered->getOpcode()!=Instruction::And)continue;
      // For a nonzero word, cttz(word)+1 is at most the position of its
      // highest possible bit plus one. For example, AND 255 limits that sum
      // to eight, so AND 15 preserves it; AND 7 would wrap eight to zero.
      auto known=computeKnownBits(filtered,function.getParent()->getDataLayout());
      unsigned maximumNext=bits-known.Zero.countLeadingOnes();
      if (!maximumNext || (cursorMask && cursorMask->getValue().getZExtValue()<maximumNext))continue;
      BinaryOperator *shift=nullptr;
      SmallVector<Value *,16> operands{filtered};
      SmallVector<Value *,4> factors;
      bool fixed=!join && loop->getLoopPreheader() && filtered->getParent()==loop->getHeader();
      SmallPtrSet<Value *,16> seen;
      while (!operands.empty()) {
        Value *operand=operands.pop_back_val();
        if (!seen.insert(operand).second)continue;
        if (loop->isLoopInvariant(operand)) {
          factors.push_back(operand);
          continue;
        }
        if (auto *candidate=dyn_cast<BinaryOperator>(operand);
            candidate && candidate->getOpcode()==Instruction::Shl && candidate->getOperand(1)==&cursor) {
          auto *all=dyn_cast<ConstantInt>(candidate->getOperand(0));
          if (all && all->isMinusOne()) {shift=candidate;continue;}
        }
        if (auto *mask=dyn_cast<BinaryOperator>(operand);mask && mask->getOpcode()==Instruction::And)
          for (Value *term:mask->operands())operands.push_back(term);
        else fixed=false;
      }
      if (!shift)continue;
      // The source must leave this iteration when the filtered word is zero.
      // Only a dominating source check grants the nonzero scan precondition.
      bool scanNonzero=false,latchNonzero=false,joined=!join;
      for (auto *block:loop->blocks()) {
        auto *test=dyn_cast<BranchInst>(block->getTerminator());
        auto *condition=test && test->isConditional()?dyn_cast<ICmpInst>(test->getCondition()):nullptr;
        auto *zero=condition?dyn_cast<ConstantInt>(condition->getOperand(1)):nullptr;
        if (!zero || !zero->isZero() || condition->getOperand(0)!=filtered)continue;
        unsigned path=condition->getPredicate()==ICmpInst::ICMP_NE?0:1;
        if (condition->getPredicate()!=ICmpInst::ICMP_NE && condition->getPredicate()!=ICmpInst::ICMP_EQ)continue;
        scanNonzero|=dominance.dominates(test->getSuccessor(path),scan->getParent());
        latchNonzero|=dominance.dominates(test->getSuccessor(path),latch) &&
                      !loop->contains(test->getSuccessor(1-path));
        if (join)
          joined|=dominance.dominates(test->getSuccessor(path),join->getIncomingBlock(progressing)) &&
                  dominance.dominates(test->getSuccessor(1-path),join->getIncomingBlock(1-progressing));
      }
      if (!scanNonzero || !latchNonzero || !joined)continue;
      if (!join && bound<=8 && maximumNext<=bound &&
          countBitmapBits(*loop,loops,dominance,cursor,shift,filtered,scan,branch,continuation,bound)) {
        ++changed;
        break;
      }
      // Filtering clears every bit below cursor. A nonzero word's first bit
      // is therefore >= cursor and < bits; adding one strictly advances it.
      // The source backedge requires next < bound. Starting at a constant
      // cursor c therefore permits at most bound-c visits, including c>0.
      // The counter test is redundant, including when
      // the bitmap changes between visits. No memory fact follows from it.
      IRBuilder<> ir(branch);ir.SetCurrentDebugLocation(branch->getDebugLoc());
      auto *iteration=PHINode::Create(ir.getInt64Ty(),2,"bitmap.iteration",&*loop->getHeader()->begin());
      iteration->addIncoming(ir.getInt64(0),outside);
      auto *advanced=ir.CreateAdd(iteration,ir.getInt64(1));iteration->addIncoming(advanced,latch);
      Value *source=branch->getCondition();if (continuation==1)source=ir.CreateNot(source);
      // For a fixed word, advancing past cttz clears exactly its lowest
      // set bit. Keep a changing word on the original cursor path.
      if (fixed) {
        IRBuilder<> entry(outside->getTerminator());
        auto mask=APInt::getHighBitsSet(bits,bits-initial->getZExtValue());
        Value *seed=ConstantInt::get(cursor.getType(),mask);
        for (auto *term:factors)seed=entry.CreateAnd(seed,term);
        auto *word=PHINode::Create(cursor.getType(),2,"bitmap.remaining",&*loop->getHeader()->begin());
        word->addIncoming(entry.CreateFreeze(seed),outside);
        filtered->replaceAllUsesWith(word);
        Value *prior=ir.CreateSub(word,ConstantInt::get(word->getType(),1));
        word->addIncoming(ir.CreateAnd(word,prior),latch);
        // With no bits above the limit, only the top bit alone can
        // advance the cursor to the limit. Keep the zero-word exit.
        if (maximumNext<=bound)
          source=ir.CreateICmpNE(word,ConstantInt::get(word->getType(),uint64_t(1)<<(bound-1)));
      }
      uint64_t visits=bound-initial->getZExtValue();
      Value *again=ir.CreateAnd(source,ir.CreateICmpULT(advanced,ir.getInt64(visits)));
      if (continuation==1)again=ir.CreateNot(again);
      branch->setCondition(again);++changed;
      errs()<<"bitmap_scan_bound "<<function.getName()<<" iterations<="<<visits<<'\n';break;
    }
  }
  return changed;
}
} // namespace ebpfos
