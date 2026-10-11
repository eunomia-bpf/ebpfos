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
      if (!branch || !branch->isConditional()) continue;
      unsigned continuation=branch->getSuccessor(0)==loop->getHeader()?0:1;
      if (branch->getSuccessor(continuation)!=loop->getHeader() ||
          loop->contains(branch->getSuccessor(1-continuation))) continue;
      auto *comparison=dyn_cast<ICmpInst>(branch->getCondition());
      if (!comparison) continue;
      for (auto &count:loop->getHeader()->phis()) {
        if (!count.getType()->isIntegerTy() || count.getNumIncomingValues()!=2) continue;
        unsigned bits=count.getType()->getIntegerBitWidth();
        if (bits<2 || bits>64) continue;
        auto *shift=dyn_cast<BinaryOperator>(count.getIncomingValueForBlock(latch));
        if (!shift || shift->getOpcode()!=Instruction::LShr) continue;
        auto *one=dyn_cast<ConstantInt>(shift->getOperand(1));
        if (!one || !one->isOne()) continue;
        Value *adjusted=shift->getOperand(0);
        bool reduces=adjusted==&count;
        if (auto *add=dyn_cast<BinaryOperator>(adjusted);
            add && add->getOpcode()==Instruction::Add && add->getOperand(0)==&count) {
          auto *decrement=dyn_cast<SExtInst>(add->getOperand(1));
          reduces=decrement && decrement->getSrcTy()->isIntegerTy(1);
        }
        if (!reduces) continue;
        auto *limit=dyn_cast<ConstantInt>(comparison->getOperand(1));
        if (!limit) continue;
        bool checksNonzero=false;
        if (comparison->getOperand(0)==adjusted && limit->equalsInt(2))
          checksNonzero=(comparison->getPredicate()==ICmpInst::ICMP_ULT && continuation==1) ||
                        (comparison->getPredicate()==ICmpInst::ICMP_UGE && continuation==0);
        if (comparison->getOperand(0)==shift && limit->isZero())
          checksNonzero=(comparison->getPredicate()==ICmpInst::ICMP_EQ && continuation==1) ||
                        (comparison->getPredicate()==ICmpInst::ICMP_NE && continuation==0);
        if (!checksNonzero) continue;

        // The first shift gives n' <= 2^(w-1)-1, even if an initial zero
        // decrements and wraps. Every backedge then requires n' > 0; later
        // decrements cannot wrap, and n' <= floor(n/2). The source exit
        // therefore occurs within w iterations for every w-bit input.
        // The counter test is redundant, including at UINT_MAX. It grants
        // no memory bounds and leaves all source exits/effects in place.
        IRBuilder<> builder(branch);builder.SetCurrentDebugLocation(branch->getDebugLoc());
        auto *iteration=PHINode::Create(builder.getInt64Ty(),2,"halving.iteration",
                                        &*loop->getHeader()->begin());
        iteration->addIncoming(builder.getInt64(0),outside);
        auto *next=builder.CreateAdd(iteration,builder.getInt64(1));
        iteration->addIncoming(next,latch);
        Value *source=branch->getCondition();
        if (continuation==1) source=builder.CreateNot(source);
        Value *again=builder.CreateAnd(source,builder.CreateICmpULT(next,builder.getInt64(bits)));
        if (continuation==1) again=builder.CreateNot(again);
        branch->setCondition(again);
        errs()<<"halving_loop_bound "<<function.getName()<<" iterations<="<<bits<<'\n';
        changed=true;
        break;
      }
    }
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
} // namespace ebpfos
