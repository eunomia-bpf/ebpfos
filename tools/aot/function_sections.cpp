// SPDX-License-Identifier: MIT
// Clang -ffunction-sections does not split explicitly placed kernel bodies.
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "../componentizer/native_linkage_metadata.h"

using namespace llvm;

namespace {
struct NativeLinkageNames : PassInfoMixin<NativeLinkageNames> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    return ebpfos::retainNativeLinkageNames(M) ?
        PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct InitSections : PassInfoMixin<InitSections> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
      // Reserve bytes independently of tracing, ABI and section lifetime.
      // LLVM emits and relaxes the entry instruction; the entry link checks
      // the resulting code and replacement contract at publication time.
      // Keep any pre-symbol CFI/call padding unchanged.
      F.addFnAttr("patchable-function-entry", "5");
      StringRef section = F.getSection();
      for (StringRef family : {".init.text.nofill", ".text", ".init.text", ".ref.text",
              ".exit.text", ".noinstr.text", ".sched.text", ".spinlock.text",
              ".cpuidle.text", ".entry.text", ".irqentry.text", ".softirqentry.text"}) {
        bool owned = section == family || section == (Twine(family)+"."+F.getName()).str();
        StringRef suffix = section;
        if (suffix.consume_front((Twine(family)+".").str()) && !suffix.empty())
          owned |= F.getName().starts_with((Twine(suffix)+".").str());
        if (auto *source = F.getSubprogram())
          for (StringRef original : {source->getName(), source->getLinkageName()})
            owned |= !original.empty() && section == (Twine(family)+"."+original).str();
        if (owned) {
          F.setSection((Twine(family)+"."+F.getName()).str());
          break;
        }
      }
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
            PB.registerFullLinkTimeOptimizationLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(NativeLinkageNames());
                });
            PB.registerOptimizerLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(InitSections());
                  MPM.addPass(NativeLinkageNames());
                });
          }};
}
