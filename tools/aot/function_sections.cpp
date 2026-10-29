// SPDX-License-Identifier: MIT
// Clang -ffunction-sections does not split explicitly placed kernel bodies.
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

using namespace llvm;

namespace {
struct InitSections : PassInfoMixin<InitSections> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    for (Function &F : M)
      if (!F.isDeclaration() &&
          (F.getSection() == ".init.text" || F.getSection() == ".ref.text"))
        F.setSection((Twine(F.getSection()) + "." + F.getName()).str());
    return PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "aot-init-sections", LLVM_VERSION_STRING,
          [](PassBuilder &PB) {
            PB.registerOptimizerLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(InitSections());
                });
          }};
}
