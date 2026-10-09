// SPDX-License-Identifier: GPL-2.0-only
// Expose small, exact-trip memory effects to ordinary LLVM alias analysis.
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
  bool unrolled=false;
  llvm::PreservedAnalyses run(llvm::Function &function,
                              llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    unrolled=false;
    auto &loops = analyses.getResult<LoopAnalysis>(function);
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto &dominators = analyses.getResult<DominatorTreeAnalysis>(function);
    auto &assumptions = analyses.getResult<AssumptionAnalysis>(function);
    auto &target = analyses.getResult<TargetIRAnalysis>(function);
    auto &remarks = analyses.getResult<OptimizationRemarkEmitterAnalysis>(function);
    struct Plan { Loop *loop; unsigned trips; };
    SmallVector<Plan> plans;
    for (Loop *loop : loops.getLoopsInPreorder()) {
      // Single exiting latch and an exact backedge count: no guessed bound,
      // runtime remainder, early-exit peeling, or nested-loop duplication.
      if (!loop->getSubLoops().empty() ||
          loop->getExitingBlock() != loop->getLoopLatch()) continue;
      auto *count = dyn_cast<SCEVConstant>(evolution.getBackedgeTakenCount(loop));
      if (!count || count->getAPInt().getActiveBits() > 4) continue;
      unsigned trips = count->getAPInt().getZExtValue() + 1;
      unsigned instructions = 0;
      bool effect = false, duplicatable = true;
      for (BasicBlock *block : loop->blocks()) {
        for (Instruction &instruction : *block) {
          if (isa<DbgInfoIntrinsic>(instruction)) continue;
          ++instructions;
          effect |= instruction.mayWriteToMemory();
          if (auto *call = dyn_cast<CallBase>(&instruction))
            duplicatable &= !call->cannotDuplicate() && !call->isConvergent();
        }
      }
      // A compiler code-size policy, unrelated to verifier limits. The
      // upstream transform preserves every volatile/atomic operation.
      if (!effect || !duplicatable || instructions > 512 / trips) continue;
      plans.push_back({loop, trips});
    }
    bool changed = false;
    for (auto plan : plans) {
      // Canonicalize only a loop with an established exact effect plan. A
      // whole-function LoopSimplify/LCSSA run changed unrelated pointer SSA
      // and broke the late source-field writer proof in rcu_segcblist_advance.
      changed |= simplifyLoop(plan.loop,&dominators,&loops,&evolution,
                              &assumptions,nullptr,false);
      if(!plan.loop->isLoopSimplifyForm())continue;
      changed |= formLCSSARecursively(*plan.loop, dominators, &loops, &evolution);
      auto result = UnrollLoop(plan.loop,
          {plan.trips, true, false, false, false, false}, &loops, &evolution,
          &dominators, &assumptions, &target, &remarks, true);
      if (result != LoopUnrollResult::Unmodified) {
        changed = true;
        unrolled = true;
        errs() << "finite_effect_loop " << function.getName()
               << " trips=" << plan.trips << '\n';
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace ebpfos
