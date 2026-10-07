// SPDX-License-Identifier: GPL-2.0-only
// Recover scalar identity after narrowing where the source guards prove it.
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
// Recognize constant addition without depending on operand order.
bool addition(Value *value, Value *&base, APInt &constant) {
  auto *binary = dyn_cast<BinaryOperator>(value);
  if (!binary || binary->getOpcode() != Instruction::Add) return false;
  auto *integer = dyn_cast<ConstantInt>(binary->getOperand(1));
  base = binary->getOperand(0);
  if (!integer) { integer = dyn_cast<ConstantInt>(binary->getOperand(0)); base = binary->getOperand(1); }
  if (!integer) return false;
  constant = integer->getValue(); return true;
}
struct GuardedIntegerRoundtrips : PassInfoMixin<GuardedIntegerRoundtrips> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    struct Plan { Instruction *result; WeakTrackingVH source; unsigned width; bool narrowed; };
    SmallVector<Plan> plans;
    for (auto &inst : instructions(function)) {
      auto *extension = dyn_cast<ZExtInst>(&inst);
      if (!extension || !extension->getType()->isIntegerTy() || !extension->getSrcTy()->isIntegerTy()) continue;
      unsigned width = extension->getSrcTy()->getIntegerBitWidth();
      Value *narrow = extension->getOperand(0), *operand = nullptr;
      APInt addend(width, 0);
      bool adjusted = addition(narrow, operand, addend);
      auto *truncation = dyn_cast<TruncInst>(adjusted ? operand : narrow);
      if (!truncation || truncation->getSrcTy() != extension->getType()) continue;
      Value *source = truncation->getOperand(0);
      if (adjusted) {
        APInt wide(extension->getType()->getIntegerBitWidth(), 0);
        Value *base = nullptr;
        if (!addition(source, base, wide) || !(wide.trunc(width) + addend).isZero()) continue;
        source = base;
      }
      APInt bound(extension->getType()->getIntegerBitWidth(), 1); bound <<= width;
      if (!evolution.isKnownPredicateAt(ICmpInst::ICMP_ULT, evolution.getSCEV(source),
                                       evolution.getConstant(bound), extension)) continue;
      plans.push_back({extension, source, width, false});
    }
    // Restore the narrow value too: its comparisons must describe the same
    // count used by address arithmetic, rather than a separate add/sub graph.
    for (auto &inst : instructions(function)) {
      if (!inst.getType()->isIntegerTy()) continue;
      unsigned width = inst.getType()->getIntegerBitWidth();
      Value *operand = nullptr;
      APInt narrowAdd(width, 0);
      if (!addition(&inst, operand, narrowAdd)) continue;
      auto *truncation = dyn_cast<TruncInst>(operand);
      if (!truncation) continue;
      Value *source = nullptr;
      unsigned wideWidth = truncation->getSrcTy()->getIntegerBitWidth();
      APInt wideAdd(wideWidth, 0);
      if (!addition(truncation->getOperand(0), source, wideAdd) ||
          !(wideAdd.trunc(width) + narrowAdd).isZero()) continue;
      APInt bound(wideWidth, 1); bound <<= width;
      if (!evolution.isKnownPredicateAt(ICmpInst::ICMP_ULT, evolution.getSCEV(source),
                                       evolution.getConstant(bound), &inst)) continue;
      plans.push_back({&inst, source, width, true});
    }
    // Prove every site in the original IR before invalidating SCEV by edits.
    for (auto plan : plans) {
      Value *replacement = plan.source;
      if (plan.narrowed) replacement = IRBuilder<>(plan.result).CreateTrunc(replacement, plan.result->getType());
      plan.result->replaceAllUsesWith(replacement); plan.result->eraseFromParent();
      errs() << "guarded_integer_roundtrip " << function.getName() << " narrow_width=" << plan.width << '\n';
    }
    return plans.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "guarded-integer-roundtrips", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-guarded-integer-roundtrips") return false;
      passes.addPass(GuardedIntegerRoundtrips()); return true;
    });
  }};
}
