// SPDX-License-Identifier: GPL-2.0-only
// Run the existing compiler rule, then name measurement BTF functions uniquely.
#define llvmGetPassPluginInfo wkOriginalSubprogramsPlugin
#include "../component_link/subprograms.cpp"
#undef llvmGetPassPluginInfo
#include "btf_function_names.h"
namespace {
struct BtfNames : llvm::PassInfoMixin<BtfNames> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    return wk::nameBtfFunctions(module) ? llvm::PreservedAnalyses::none()
                                     : llvm::PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "wk-measurement-subprograms", LLVM_VERSION_STRING,
    [](llvm::PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](llvm::StringRef name,
          llvm::ModulePassManager &passes, llvm::ArrayRef<llvm::PassBuilder::PipelineElement>) {
        if (name != "ebpfos-component-subprograms") return false;
        passes.addPass(Subprograms());
        passes.addPass(BtfNames());
        return true;
      });
      wkOriginalSubprogramsPlugin().RegisterPassBuilderCallbacks(builder);
    }};
}
