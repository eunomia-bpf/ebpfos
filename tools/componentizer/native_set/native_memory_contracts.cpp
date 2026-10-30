// SPDX-License-Identifier: GPL-2.0-only
#include "native_memory_contracts.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct NativeMemoryContracts : PassInfoMixin<NativeMemoryContracts> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return ebpfos::native_set::inferNativeMemoryContracts(module) ?
        PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "native-memory-contracts", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback([](ModulePassManager &passes, OptimizationLevel) {
          passes.addPass(NativeMemoryContracts());
        });
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
                                                    ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "native-memory-contracts") return false;
          passes.addPass(NativeMemoryContracts()); return true;
        });
      }};
}
