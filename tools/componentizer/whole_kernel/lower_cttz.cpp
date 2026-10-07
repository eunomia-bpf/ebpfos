// SPDX-License-Identifier: GPL-2.0
/* Expand LLVM cttz to ordinary integer operations for the BPF v3 backend. */
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

using namespace llvm;

namespace {
struct LowerCttz : PassInfoMixin<LowerCttz> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<IntrinsicInst *, 16> calls;
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : block)
          if (auto *intrinsic = dyn_cast<IntrinsicInst>(&instruction))
            if (intrinsic->getIntrinsicID() == Intrinsic::cttz &&
                (intrinsic->getType()->isIntegerTy(32) ||
                 intrinsic->getType()->isIntegerTy(64)))
              calls.push_back(intrinsic);

    for (IntrinsicInst *call : calls) {
      IRBuilder<> builder(call);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *type = cast<IntegerType>(call->getType());
      unsigned width = type->getBitWidth();
      Value *input = call->getArgOperand(0);
      Value *word = input;
      Value *count = ConstantInt::get(type, 0);
      for (unsigned step = width / 2; step; step /= 2) {
        Value *low = builder.CreateAnd(
            word, ConstantInt::get(type, APInt::getLowBitsSet(width, step)));
        Value *empty = builder.CreateICmpEQ(low, ConstantInt::get(type, 0));
        word = builder.CreateSelect(
            empty, builder.CreateLShr(word, step), word);
        count = builder.CreateSelect(
            empty, builder.CreateAdd(count, ConstantInt::get(type, step)), count);
      }
      // Returning the width on zero also refines cttz's zero-undef form.
      count = builder.CreateSelect(
          builder.CreateICmpEQ(input, ConstantInt::get(type, 0)),
          ConstantInt::get(type, width), count);
      call->replaceAllUsesWith(count);
      call->eraseFromParent();
    }
    errs() << "CTTZ_LOWERING lowered=" << calls.size() << '\n';
    return calls.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-lower-cttz", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            // O2's loop-idiom recognition can introduce cttz from a bitmap
            // scan after the explicit early lowering. BPF v3 cannot select
            // that node. Lower again at the end of the optimizer pipeline;
            // no bound, memory access, ordering or pointer contract changes.
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &manager, OptimizationLevel) {
                  manager.addPass(LowerCttz());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-lower-cttz") return false;
                  manager.addPass(LowerCttz());
                  return true;
                });
          }};
}
