// SPDX-License-Identifier: GPL-2.0-only
// Expose a proved geometric termination bound without changing source work.
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"

namespace ebpfos {
struct HalvingLoopBounds : llvm::PassInfoMixin<HalvingLoopBounds> {
  llvm::PreservedAnalyses run(llvm::Function &function,
                              llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    auto &loops=analyses.getResult<LoopAnalysis>(function);
    bool changed=false;
    for (auto *loop:loops.getLoopsInPreorder()) {
      auto *outside=loop->getLoopPredecessor(),*latch=loop->getLoopLatch();
      if (!outside || !latch || !loop->getSubLoops().empty()) continue;
      auto *branch=dyn_cast<BranchInst>(latch->getTerminator());
      bool atHeader=branch && branch->isUnconditional() &&
          branch->getSuccessor(0)==loop->getHeader();
      if(atHeader)branch=dyn_cast<BranchInst>(loop->getHeader()->getTerminator());
      if (!branch || !branch->isConditional()) continue;
      unsigned continuation=atHeader ? (loop->contains(branch->getSuccessor(0))?0:1) :
          (branch->getSuccessor(0)==loop->getHeader()?0:1);
      if ((!atHeader && branch->getSuccessor(continuation)!=loop->getHeader()) ||
          (atHeader && !loop->contains(branch->getSuccessor(continuation))) ||
          loop->contains(branch->getSuccessor(1-continuation))) continue;
      auto *comparison=dyn_cast<ICmpInst>(branch->getCondition());
      if (!comparison) continue;
      for (auto &count:loop->getHeader()->phis()) {
        if (!count.getType()->isIntegerTy() || count.getNumIncomingValues()!=2) continue;
        unsigned bits=count.getType()->getIntegerBitWidth();
        if (bits<2 || bits>64) continue;
        auto *shift=dyn_cast<BinaryOperator>(count.getIncomingValueForBlock(latch));
        if (!shift || shift->getOpcode()!=Instruction::LShr) continue;
        auto *amount=dyn_cast<ConstantInt>(shift->getOperand(1));
        if (!amount || amount->isZero() || amount->getLimitedValue()>=bits) continue;
        unsigned step=amount->getZExtValue();
        Value *adjusted=shift->getOperand(0);
        bool reduces=adjusted==&count;
        if (auto *add=dyn_cast<BinaryOperator>(adjusted);
            step==1 && add && add->getOpcode()==Instruction::Add && add->getOperand(0)==&count) {
          auto *decrement=dyn_cast<SExtInst>(add->getOperand(1));
          reduces=decrement && decrement->getSrcTy()->isIntegerTy(1);
        }
        if (!reduces) continue;
        auto *limit=dyn_cast<ConstantInt>(comparison->getOperand(1));
        bool checksNonzero=false;
        if (!atHeader && limit && comparison->getOperand(0)==adjusted &&
            limit->getValue()==APInt(bits,1).shl(step))
          checksNonzero=(comparison->getPredicate()==ICmpInst::ICMP_ULT && continuation==1) ||
                        (comparison->getPredicate()==ICmpInst::ICMP_UGE && continuation==0);
        if (!atHeader && limit && comparison->getOperand(0)==shift && limit->isZero())
          checksNonzero=(comparison->getPredicate()==ICmpInst::ICMP_EQ && continuation==1) ||
                        (comparison->getPredicate()==ICmpInst::ICMP_NE && continuation==0);
        // A plain logical shift loses at least step bits on every trip.
        // An unsigned strict lower threshold excludes zero regardless of
        // its value. A header test guards entry to the body; a latch test
        // can also use the old value if its final zero trip is retained.
        bool finalZeroTrip=false;
        for(Value *tested : {static_cast<Value *>(shift),static_cast<Value *>(&count)}) {
          if(adjusted!=&count || checksNonzero || (atHeader && tested!=&count))continue;
          auto predicate=comparison->getPredicate();
          Value *other=nullptr;
          if(comparison->getOperand(0)==tested)other=comparison->getOperand(1);
          else if(comparison->getOperand(1)==tested) {
            other=comparison->getOperand(0);predicate=comparison->getSwappedPredicate();
          }
          if(other) {
            if(continuation==1)predicate=CmpInst::getInversePredicate(predicate);
            auto *zero=dyn_cast<ConstantInt>(other);
            checksNonzero = predicate==CmpInst::ICMP_UGT ||
                (predicate==CmpInst::ICMP_NE && zero && zero->isZero());
            // A rotated source header can test the old value after doing
            // the shift. Keep its final zero-valued trip and every effect.
            finalZeroTrip=checksNonzero && !atHeader && tested==&count;
          }
        }
        if (!checksNonzero) continue;

        // Each shift removes step bits, so zero is reached within ceil(w/s)
        // shifts. The decrement variant uses s=1: its first shift bounds
        // even an initial zero that wraps, and later decrements cannot wrap.
        // A rotated test of the old value can execute one final zero trip.
        // The counter test is redundant, including at UINT_MAX. It grants
        // no memory bounds and leaves all source exits/effects in place.
        unsigned maximum=(bits+step-1)/step+(finalZeroTrip?1:0);
        IRBuilder<> builder(branch);builder.SetCurrentDebugLocation(branch->getDebugLoc());
        auto *iteration=PHINode::Create(builder.getInt64Ty(),2,"halving.iteration",
                                        &*loop->getHeader()->begin());
        iteration->addIncoming(builder.getInt64(0),outside);
        IRBuilder<> advance(latch->getTerminator());
        advance.SetCurrentDebugLocation(branch->getDebugLoc());
        auto *next=advance.CreateAdd(iteration,builder.getInt64(1));
        iteration->addIncoming(next,latch);
        Value *source=branch->getCondition();
        if (continuation==1) source=builder.CreateNot(source);
        Value *again=builder.CreateAnd(source,builder.CreateICmpULT(atHeader?iteration:next,builder.getInt64(maximum)));
        if (continuation==1) again=builder.CreateNot(again);
        branch->setCondition(again);
        errs()<<"halving_loop_bound "<<function.getName()<<" iterations<="<<maximum<<'\n';
        changed=true;
        break;
      }
    }
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
} // namespace ebpfos
