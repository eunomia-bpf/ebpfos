// SPDX-License-Identifier: GPL-2.0
#include "../idioms/local_suffix_sets.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/LowerMemIntrinsics.h"

using namespace llvm;

namespace {
struct LowerDynamicMemset : PassInfoMixin<LowerDynamicMemset> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<MemSetInst *, 8> calls;
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : block)
          if (auto *memset = dyn_cast<MemSetInst>(&instruction))
            if (!isa<ConstantInt>(memset->getLength()))
              calls.push_back(memset);
    for (MemSetInst *memset : calls) {
      if (!ebpfos::expandLocalSuffixSet(*memset)) expandMemSetAsLoop(memset);
      memset->eraseFromParent();
    }
    return calls.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-lower-dynamic-memset", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-lower-dynamic-memset") return false;
                  manager.addPass(LowerDynamicMemset());
                  return true;
                });
          }};
}
