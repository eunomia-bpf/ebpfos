// SPDX-License-Identifier: GPL-2.0-only
// Expose the production preparation rule directly to its compiler controls.
#include "finite_recursion.h"
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
struct TestFiniteRecursion : llvm::PassInfoMixin<TestFiniteRecursion> {
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &) {
    return ebpfos::specializeFiniteRecursion(module)?llvm::PreservedAnalyses::none():llvm::PreservedAnalyses::all();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"finite-recursion-controls",LLVM_VERSION_STRING,[](llvm::PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](llvm::StringRef name,llvm::ModulePassManager &manager,
        llvm::ArrayRef<llvm::PassBuilder::PipelineElement>) {
      if(name!="test-finite-recursion")return false;
      manager.addPass(TestFiniteRecursion());return true;
    });
  }};
}
