// SPDX-License-Identifier: MIT
// Clang -ffunction-sections does not split explicitly placed kernel bodies.
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

using namespace llvm;

namespace {
struct InitSections : PassInfoMixin<InitSections> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
      StringRef section = F.getSection();
      if (section == ".text" || section == ".init.text" || section == ".init.text.nofill" ||
          section == ".ref.text" || section == ".exit.text" || section == ".noinstr.text" ||
          section == ".sched.text" || section == ".spinlock.text" || section == ".cpuidle.text" ||
          section == ".entry.text" || section == ".irqentry.text" || section == ".softirqentry.text")
        F.setSection((Twine(section) + "." + F.getName()).str());
    }
    return PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "aot-init-sections", LLVM_VERSION_STRING,
          [](PassBuilder &PB) {
            PB.registerFullLinkTimeOptimizationLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) { MPM.addPass(InitSections()); });
            PB.registerOptimizerLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(InitSections());
                });
          }};
}
