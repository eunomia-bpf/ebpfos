// SPDX-License-Identifier: GPL-2.0-only
// Keep a nonzero guard on the same scalar quotient used by its guarded loop.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/KnownBits.h"
using namespace llvm;
namespace {
struct ScaledNonzeroGuards : PassInfoMixin<ScaledNonzeroGuards> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto &dominators = analyses.getResult<DominatorTreeAnalysis>(function);
    const auto &layout = function.getParent()->getDataLayout();
    SmallVector<ICmpInst *> comparisons;
    for (auto &inst : instructions(function)) if (auto *cmp = dyn_cast<ICmpInst>(&inst)) comparisons.push_back(cmp);
    bool changed = false;
    for (auto *cmp : comparisons) {
      if (!cmp->isEquality()) continue;
      Value *value = cmp->getOperand(0);
      auto *zero = dyn_cast<ConstantInt>(cmp->getOperand(1));
      if (!zero || !zero->isZero() || !value->getType()->isIntegerTy()) continue;
      unsigned lowZeros = computeKnownBits(value, layout, 0, nullptr, cmp).countMinTrailingZeros();
      if (!lowZeros) continue;
      SmallVector<BinaryOperator *> shifts;
      unsigned amount = 0;
      for (User *user : value->users()) {
        auto *shift = dyn_cast<BinaryOperator>(user);
        if (!shift || shift->getOpcode() != Instruction::LShr || shift->getOperand(0) != value ||
            !dominators.dominates(cmp, shift)) continue;
        auto *constant = dyn_cast<ConstantInt>(shift->getOperand(1));
        if (!constant || constant->isZero() || constant->getValue().uge(value->getType()->getIntegerBitWidth())) continue;
        unsigned candidate = constant->getZExtValue();
        if (candidate > lowZeros || (amount && amount != candidate)) continue;
        amount = candidate; shifts.push_back(shift);
      }
      if (shifts.empty()) continue;
      IRBuilder<> builder(cmp); builder.SetCurrentDebugLocation(cmp->getDebugLoc());
      Value *quotient = builder.CreateLShr(value, amount, "guarded.quotient");
      cmp->setOperand(0, quotient);
      for (auto *shift : shifts) { shift->replaceAllUsesWith(quotient); shift->eraseFromParent(); }
      changed = true;
      errs() << "scaled_nonzero_guard " << function.getName() << " shift=" << amount << '\n';
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "scaled-nonzero-guards", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-scaled-nonzero-guards") return false;
      passes.addPass(ScaledNonzeroGuards()); return true;
    });
  }};
}
