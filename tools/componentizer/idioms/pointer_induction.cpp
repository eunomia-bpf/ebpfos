// SPDX-License-Identifier: GPL-2.0-only
// Express coupled pointer/count recurrences using the existing pointer origin.
#include "pointer_ssa_origin.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct PointerInduction : PassInfoMixin<PointerInduction> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto &se = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto &dt = analyses.getResult<DominatorTreeAnalysis>(function);
    const auto &layout = function.getParent()->getDataLayout();
    struct Plan { PHINode *pointer; WeakTrackingVH origin; PHINode *count; APInt offset; };
    SmallVector<Plan> plans;
    for (auto &block : function) for (auto &phi : block.phis()) {
      if (!phi.getType()->isPointerTy() || layout.isNonIntegralPointerType(phi.getType()) ||
          layout.getPointerTypeSizeInBits(phi.getType()) != layout.getIndexTypeSizeInBits(phi.getType())) continue;
      auto *pointerRec = dyn_cast<SCEVAddRecExpr>(se.getSCEV(&phi));
      if (!pointerRec || !pointerRec->isAffine() || pointerRec->getLoop()->getHeader() != &block) continue;
      auto *base = dyn_cast<SCEVUnknown>(se.getPointerBase(pointerRec->getStart()));
      Value *origin = base ? base->getValue() : nullptr;
      if (!origin || origin == &phi || origin->getType() != phi.getType()) continue;
      if (auto *definition = dyn_cast<Instruction>(origin))
        if (pointerRec->getLoop()->contains(definition) || !dt.dominates(definition, &phi)) continue;
      SmallPtrSet<Value *, 32> seen;
      bool rooted = false;
      if (!ebpfos::sameOrigin(&phi, origin, seen, rooted) || !rooted) continue;
      const SCEV *startOffset = se.getMinusSCEV(pointerRec->getStart(), base);
      for (auto &count : block.phis()) {
        if (!count.getType()->isIntegerTy(layout.getIndexTypeSizeInBits(phi.getType()))) continue;
        auto *countRec = dyn_cast<SCEVAddRecExpr>(se.getSCEV(&count));
        if (!countRec || !countRec->isAffine() || countRec->getLoop() != pointerRec->getLoop() ||
            countRec->getStepRecurrence(se) != pointerRec->getStepRecurrence(se)) continue;
        auto *offset = dyn_cast<SCEVConstant>(se.getMinusSCEV(startOffset, countRec->getStart()));
        if (!offset) continue;
        plans.push_back({&phi, origin, &count, offset->getAPInt()});
        break;
      }
    }
    // All proofs refer to the original IR. Tracked origins follow earlier
    // substitutions (including an outer loop cursor); integer PHIs remain.
    for (const auto &plan : plans) {
      IRBuilder<> builder(&*plan.pointer->getParent()->getFirstInsertionPt());
      Value *offset = builder.CreateAdd(plan.count, ConstantInt::get(plan.count->getType(), plan.offset), "cursor.offset");
      Value *cursor = builder.CreateGEP(builder.getInt8Ty(), static_cast<Value *>(plan.origin), offset, "cursor.pointer");
      plan.pointer->replaceAllUsesWith(cursor);
      plan.pointer->eraseFromParent();
      errs() << "pointer_induction " << function.getName() << '\n';
    }
    return plans.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "pointer-induction", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-pointer-induction") return false;
      passes.addPass(PointerInduction()); return true;
    });
  }};
}
