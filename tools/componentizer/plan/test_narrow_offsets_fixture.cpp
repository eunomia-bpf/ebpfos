// SPDX-License-Identifier: GPL-2.0-only
// Test input transformation: removing inbounds weakens an optimization promise
// without changing any address computed by this instruction-family program.
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
struct PlainOffsets : PassInfoMixin<PlainOffsets> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    for (auto &function:module) for (auto &instruction:instructions(function))
      if (auto *address=dyn_cast<GetElementPtrInst>(&instruction)) address->setIsInBounds(false);
    return PreservedAnalyses::none();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"p-narrow-offset-fixture","1",[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,
        ArrayRef<PassBuilder::PipelineElement>) {
      if(name!="p-narrow-offset-fixture") return false;
      passes.addPass(PlainOffsets());return true;
    });
  }};
}
