// SPDX-License-Identifier: GPL-2.0-only
// Reuse a dominating pointer when scalar evolution proves an exact identity.
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
bool sameOrigin(Value *value, Value *origin, SmallPtrSetImpl<Value *> &seen, bool &rooted) {
  if (value == origin) { rooted = true; return true; }
  if (!seen.insert(value).second) return true;
  if (auto *gep = dyn_cast<GetElementPtrInst>(value)) return sameOrigin(gep->getPointerOperand(), origin, seen, rooted);
  if (auto *phi = dyn_cast<PHINode>(value)) {
    for (Value *incoming : phi->incoming_values()) if (!sameOrigin(incoming, origin, seen, rooted)) return false;
    return true;
  }
  if (auto *select = dyn_cast<SelectInst>(value))
    return sameOrigin(select->getTrueValue(), origin, seen, rooted) && sameOrigin(select->getFalseValue(), origin, seen, rooted);
  return false;
}
struct PointerIdentities : PassInfoMixin<PointerIdentities> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto &dominators = analyses.getResult<DominatorTreeAnalysis>(function);
    const auto &layout = function.getParent()->getDataLayout();
    struct Plan { GetElementPtrInst *gep; WeakTrackingVH origin; };
    SmallVector<Plan> plans;
    for (auto &inst : instructions(function)) {
      auto *gep = dyn_cast<GetElementPtrInst>(&inst);
      if (!gep || layout.isNonIntegralPointerType(gep->getType()) ||
          layout.getPointerTypeSizeInBits(gep->getType()) != layout.getIndexTypeSizeInBits(gep->getType())) continue;
      auto *expression = dyn_cast<SCEVUnknown>(evolution.getSCEV(gep));
      Value *origin = expression ? expression->getValue() : nullptr;
      if (!origin || origin == gep || origin->getType() != gep->getType()) continue;
      if (auto *definition = dyn_cast<Instruction>(origin)) if (!dominators.dominates(definition, gep)) continue;
      SmallPtrSet<Value *, 32> seen;
      bool rooted = false;
      if (!sameOrigin(gep, origin, seen, rooted) || !rooted) continue;
      plans.push_back({gep, origin});
    }
    for (auto plan : plans) {
      plan.gep->replaceAllUsesWith(plan.origin); plan.gep->eraseFromParent();
      errs() << "pointer_identity " << function.getName() << '\n';
    }
    return plans.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "pointer-identities", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-pointer-identities") return false;
      passes.addPass(PointerIdentities()); return true;
    });
  }};
}
