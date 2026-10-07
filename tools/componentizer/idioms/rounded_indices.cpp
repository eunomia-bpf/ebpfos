// SPDX-License-Identifier: GPL-2.0-only
// Widen source-proved nonnegative rounded tail indices before decrementing.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/KnownBits.h"
using namespace llvm;
using namespace llvm::PatternMatch;

// Every use must be a direct call to this local, non-interposable definition.
// KnownBits is queried at each call, never supplied as an assumed attribute.
static bool noRoundingWrap(Argument *argument, const APInt &rounding,
                           const DataLayout &layout) {
  Function *function = argument->getParent();
  if (!function->hasLocalLinkage() || function->use_empty() ||
      !argument->hasAttribute(Attribute::NoUndef)) return false;
  APInt limit = APInt::getMaxValue(rounding.getBitWidth()) - rounding;
  for (Use &use : function->uses()) {
    auto *call = dyn_cast<CallBase>(use.getUser());
    if (!call || &use != &call->getCalledOperandUse() ||
        call->arg_size() != function->arg_size()) return false;
    Value *value = call->getArgOperand(argument->getArgNo());
    if (value->getType() != argument->getType() ||
        computeKnownBits(value, layout, 0, nullptr, call).getMaxValue().ugt(limit))
      return false;
  }
  return true;
}

static bool nonzeroGuard(Value *value, Instruction *site, DominatorTree &tree) {
  for (BasicBlock &block : *site->getFunction()) {
    auto *branch = dyn_cast<BranchInst>(block.getTerminator());
    if (!branch || !branch->isConditional()) continue;
    auto *comparison = dyn_cast<ICmpInst>(branch->getCondition());
    if (!comparison || !comparison->isEquality()) continue;
    Value *test = comparison->getOperand(0);
    if (!match(comparison->getOperand(1), m_Zero())) {
      if (!match(comparison->getOperand(0), m_Zero())) continue;
      test = comparison->getOperand(1);
    }
    Value *masked = nullptr; ConstantInt *mask = nullptr;
    if (test != value &&
        (!match(test, m_c_And(m_Value(masked), m_ConstantInt(mask))) ||
         masked != value || mask->isZero())) continue;
    unsigned edge = comparison->getPredicate() == ICmpInst::ICMP_NE ? 0 : 1;
    if (tree.dominates(BasicBlockEdge(&block, branch->getSuccessor(edge)),
                       site->getParent())) return true;
  }
  return false;
}

struct RoundedIndices : PassInfoMixin<RoundedIndices> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const DataLayout &layout = module.getDataLayout();
    unsigned changed = 0;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      DominatorTree tree(function);
      SmallVector<ZExtInst *, 8> candidates;
      for (Instruction &instruction : instructions(function))
        if (auto *extension = dyn_cast<ZExtInst>(&instruction)) candidates.push_back(extension);
      for (ZExtInst *extension : candidates) {
        Value *predecessor = extension->getOperand(0);
        ConstantInt *tailShift = nullptr;
        if (auto *shift = dyn_cast<BinaryOperator>(predecessor);
            shift && shift->getOpcode() == Instruction::LShr) {
          tailShift = dyn_cast<ConstantInt>(shift->getOperand(1));
          if (!tailShift || tailShift->getValue().uge(predecessor->getType()->getIntegerBitWidth())) continue;
          predecessor = shift->getOperand(0);
        }
        Value *count = nullptr;
        if (!match(predecessor, m_c_Add(m_Value(count), m_AllOnes()))) continue;
        Value *rounded = nullptr; ConstantInt *power = nullptr, *rounding = nullptr;
        if (!match(count, m_LShr(m_Value(rounded), m_ConstantInt(power)))) continue;
        unsigned width = count->getType()->getIntegerBitWidth();
        if (power->isZero() || power->getValue().uge(width)) continue;
        unsigned shift = power->getZExtValue();
        Value *length = nullptr;
        if (!match(rounded, m_c_Add(m_Value(length), m_ConstantInt(rounding))) ||
            rounding->getValue() != APInt::getLowBitsSet(width, shift)) continue;
        auto *argument = dyn_cast<Argument>(length);
        if (!argument || !noRoundingWrap(argument, rounding->getValue(), layout) ||
            !nonzeroGuard(length, extension, tree)) continue;
        // 0 < n <= MAX-(2^k-1) gives 1 <= ceil(n/2^k) <= 2^(w-k)-1.
        // For q >= 1: floor((q-1)/2^s) = ceil(q/2^s)-1. Widen before
        // rounding/decrementing so addressing scales a bounded count before
        // subtracting the constant final element. No guard or access changes.
        IRBuilder<> builder(extension);
        Type *wide = extension->getType();
        Value *index = builder.CreateZExt(count, wide, "rounded.count");
        if (tailShift) {
          unsigned bits = wide->getIntegerBitWidth();
          unsigned shift = tailShift->getZExtValue();
          index = builder.CreateAdd(index,
              ConstantInt::get(wide, APInt::getLowBitsSet(bits, shift)), "rounded.up");
          index = builder.CreateLShr(index, ConstantInt::get(wide, shift), "rounded.words");
        }
        Value *result = builder.CreateAdd(index, ConstantInt::getAllOnesValue(wide), "rounded.last");
        extension->replaceAllUsesWith(result);
        extension->eraseFromParent();
        errs() << "ROUNDED_INDEX " << function.getName() << '\n';
        ++changed;
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "rounded-indices", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-rounded-indices") return false;
        manager.addPass(RoundedIndices()); return true;
      });
    }};
}
