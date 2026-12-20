// SPDX-License-Identifier: GPL-2.0-only
// Expose small, statically bounded memory operations.
#pragma once
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/OptimizationRemarkEmitter.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/UnrollLoop.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"

namespace ebpfos {
struct FiniteEffectLoops : llvm::PassInfoMixin<FiniteEffectLoops> {
  enum class Mode { Full, PartialStores, ByteReads };
  bool unrolled=false;
  Mode mode;
  explicit FiniteEffectLoops(Mode mode=Mode::Full):mode(mode) {}
  llvm::PreservedAnalyses run(llvm::Function &function,
                              llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    unrolled=false;
    const bool partial=mode==Mode::PartialStores, reads=mode==Mode::ByteReads;
    if((partial || reads) && (function.hasOptNone() || function.hasMinSize()))
      return PreservedAnalyses::all();
    auto &loops = analyses.getResult<LoopAnalysis>(function);
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto &dominators = analyses.getResult<DominatorTreeAnalysis>(function);
    auto &assumptions = analyses.getResult<AssumptionAnalysis>(function);
    auto &target = analyses.getResult<TargetIRAnalysis>(function);
    auto &remarks = analyses.getResult<OptimizationRemarkEmitterAnalysis>(function);
    struct Plan { Loop *loop; unsigned trips, factor; };
    SmallVector<Plan> plans;
    for (Loop *loop : loops.getLoopsInPreorder()) {
      if (!loop->getSubLoops().empty()) continue;
      unsigned trips;
      if (reads) {
        // A comparison may stop on a mismatch before the counted latch.
        // Keep those exits in every copy, including the first iteration.
        auto *latch=loop->getLoopLatch();
        if (!latch || !loop->isLoopExiting(latch)) continue;
        trips=evolution.getSmallConstantTripCount(loop,latch);
        // A short variable-length read can have a proven maximum but no
        // fixed count. Use the bound only as the expansion factor. LLVM
        // retains the source exit test for each reachable shorter length.
        if (!trips && loop->getExitingBlock()==latch)
          trips=evolution.getSmallConstantMaxTripCount(loop);
        if (trips<2 || trips>8) continue;
      } else {
        if (loop->getExitingBlock() != loop->getLoopLatch()) continue;
        auto *count = dyn_cast<SCEVConstant>(evolution.getBackedgeTakenCount(loop));
        if (!count || count->getAPInt().getActiveBits() > (partial?10:4)) continue;
        trips = count->getAPInt().getZExtValue() + 1;
      }
      if(partial && (trips<16 || trips%4 || loop->getNumBlocks()!=1))continue;
      // Source unroll directives and an earlier partial expansion remain
      // authoritative. This is a code-size choice, never an execution cap.
      if((partial || reads) && loop->getLoopID() &&
         (GetUnrollMetadata(loop->getLoopID(),"llvm.loop.unroll.disable") ||
          GetUnrollMetadata(loop->getLoopID(),"llvm.loop.unroll.full") ||
          GetUnrollMetadata(loop->getLoopID(),"llvm.loop.unroll.count")))continue;
      unsigned instructions = 0;
      bool effect = false, store = false, byteRead = false, duplicatable = true;
      for (BasicBlock *block : loop->blocks()) {
        for (Instruction &instruction : *block) {
          if (isa<DbgInfoIntrinsic>(instruction)) continue;
          ++instructions;
          if (reads) {
            if (auto *load=dyn_cast<LoadInst>(&instruction)) {
              byteRead=true;
              duplicatable &= load->isSimple() && load->getType()->isIntegerTy(8);
            } else if (instruction.mayReadOrWriteMemory() || isa<CallBase>(instruction))
              duplicatable=false;
          }
          effect |= instruction.mayWriteToMemory();
          store |= isa<StoreInst>(instruction);
          if (auto *call = dyn_cast<CallBase>(&instruction))
            duplicatable &= !call->cannotDuplicate() && !call->isConvergent();
        }
      }
      // Bound duplicated code, never the number of source iterations.
      unsigned factor=partial?4:trips;
      unsigned budget=reads?240:partial?128:512;
      if (!duplicatable || (reads ? !byteRead : !effect) || (partial && !store) ||
          instructions > budget / factor) continue;
      plans.push_back({loop, trips, factor});
    }
    bool changed = false;
    for (auto plan : plans) {
      // Canonicalize only a loop selected for expansion. A
      // whole-function LoopSimplify/LCSSA run changed unrelated pointer SSA
      // and broke the late source-field writer proof in rcu_segcblist_advance.
      changed |= simplifyLoop(plan.loop,&dominators,&loops,&evolution,
                              &assumptions,nullptr,false);
      if(!plan.loop->isLoopSimplifyForm())continue;
      changed |= formLCSSARecursively(*plan.loop, dominators, &loops, &evolution);
      auto result = UnrollLoop(plan.loop,
          {plan.factor, true, false, false, false, false}, &loops, &evolution,
          &dominators, &assumptions, &target, &remarks, true);
      if (result != LoopUnrollResult::Unmodified) {
        changed = true;
        unrolled = true;
        if(partial && result==LoopUnrollResult::PartiallyUnrolled)
          plan.loop->setLoopAlreadyUnrolled();
        errs() << (reads?"finite_byte_reads ":partial?"partial_effect_loop ":"finite_effect_loop ") << function.getName()
               << " trips=" << plan.trips;
        if(partial)errs()<<" factor="<<plan.factor;
        errs()<<'\n';
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace ebpfos
