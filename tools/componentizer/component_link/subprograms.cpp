// SPDX-License-Identifier: GPL-2.0-only
#include "subprograms.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

namespace {
struct Subprograms : llvm::PassInfoMixin<Subprograms> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    return component_link::finalizeSubprograms(module)
      ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-component-subprograms", LLVM_VERSION_STRING,
    [](llvm::PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](llvm::StringRef name, llvm::ModulePassManager &passes,
          llvm::ArrayRef<llvm::PassBuilder::PipelineElement>) {
        if (name != "ebpfos-component-subprograms") return false;
        passes.addPass(Subprograms());
        return true;
      });
    }};
}
