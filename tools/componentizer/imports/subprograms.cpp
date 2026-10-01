// SPDX-License-Identifier: GPL-2.0-only
// Preserve each surviving C definition as a callable BPF global subprogram.
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

using namespace llvm;

namespace {
struct GlobalSubprograms : PassInfoMixin<GlobalSubprograms> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (Function &function : module) {
      if (function.isDeclaration() || function.getName().starts_with("llvm."))
        continue;
      if (function.hasLocalLinkage()) {
        function.setLinkage(GlobalValue::ExternalLinkage);
        function.setDSOLocal(true);
        // Kernel text sections are not BPF entry sections. These definitions
        // are called as subprograms from the component's selected entry.
        function.setSection("");
        changed = true;
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-global-subprograms", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-global-subprograms") return false;
                  manager.addPass(GlobalSubprograms());
                  return true;
                });
          }};
}
