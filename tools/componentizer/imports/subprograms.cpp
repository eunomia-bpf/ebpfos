// SPDX-License-Identifier: GPL-2.0-only
// Preserve each surviving C definition as a callable BPF global subprogram.
#include "llvm/IR/Module.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <set>
#include <string>

using namespace llvm;

namespace {
struct GlobalSubprograms : PassInfoMixin<GlobalSubprograms> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    // Assembly sections belong to the convention/MC passes. Initcall and
    // export tables are inputs to whole-kernel initialization and linking;
    // they must not disappear to make an isolated object easier to open.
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
                  if (name == "u-global-subprograms")
                    manager.addPass(GlobalSubprograms());
                  else return false;
                  return true;
                });
          }};
}
