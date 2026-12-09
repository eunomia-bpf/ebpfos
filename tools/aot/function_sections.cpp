// SPDX-License-Identifier: MIT
// Clang -ffunction-sections does not split explicitly placed kernel bodies.
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "../componentizer/plan/runtime_capture.h"
#include "../componentizer/native_linkage_metadata.h"
#include "../componentizer/component_link/parameter_debug.h"
#include "../componentizer/whole_kernel/sleepable_tags.h"
using namespace llvm;

namespace {
struct NativeCaptures : PassInfoMixin<NativeCaptures> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    return runtime_capture::lowerInitializers(M, true) ?
        PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct NativeLinkageNames : PassInfoMixin<NativeLinkageNames> {
  bool finalLTO;
  explicit NativeLinkageNames(bool finalLTO = false) : finalLTO(finalLTO) {}
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    bool changed = false;
    // Keep source identity stable. The module identifier remains LTO's
    // real output stem: save-temps writes artifacts using that identifier.
    if (std::getenv("EBPFOS_NATIVE_SOURCE_TREE")) {
      auto file=ebpfos::debugSourcePath(M.getSourceFileName());
      changed |= file!=M.getSourceFileName();
      M.setSourceFileName(file);
    }
    if (finalLTO)
      for (Function &F : M) changed |= component_link::normalizePrivateParameters(F);
    changed |= ebpfos::retainNativeLinkageNames(M);
    return changed ?
        PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
// B1: emit fn:sleepable decl tags for the safe policy from the final
// LTO call graph. Shared with the native preparation plugin.
struct SleepableTags : PassInfoMixin<SleepableTags> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    return ebpfos::sleepable_tags::markSleepableFunctions(M) ?
        PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct InitSections : PassInfoMixin<InitSections> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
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
                [](ModulePassManager &MPM, OptimizationLevel) {
                  // Captures belong to the complete image, after all patch
                  // loops are visible. Frontend units cannot close a group.
                  MPM.addPass(NativeCaptures());
                  MPM.addPass(InitSections());
                });
            PB.registerFullLinkTimeOptimizationLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(NativeLinkageNames(true));
                  // B1: classify blocking reachability for the safe policy
                  // before the final image IR is captured.
                  MPM.addPass(SleepableTags());
                });
            PB.registerOptimizerLastEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(InitSections());
                  MPM.addPass(NativeLinkageNames());
                });
          }};
}
