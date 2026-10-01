// SPDX-License-Identifier: GPL-2.0
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

using namespace llvm;

namespace {
class LowerBlockingWait : public PassInfoMixin<LowerBlockingWait> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Function *marker = module.getFunction("ebpfos_arch_wait_locked");
    if (!marker || marker->use_empty()) return PreservedAnalyses::all();
    if (!marker->isDeclaration())
      report_fatal_error("arch wait marker must be an import");
    for (User *user : marker->users()) {
      auto *call = dyn_cast<CallBase>(user);
      if (!call || call->getCalledFunction() != marker)
        report_fatal_error("arch wait marker must be called directly");
    }
    Function *effect = module.getFunction("ebpfos_arch_wait_effect");
    if (!effect || effect->isDeclaration() ||
        effect->getFunctionType() != marker->getFunctionType())
      report_fatal_error("arch wait effect is missing");
    marker->replaceAllUsesWith(effect);
    marker->eraseFromParent();
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "w-blocking", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  passes.addPass(LowerBlockingWait());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "w-blocking") return false;
                  passes.addPass(LowerBlockingWait());
                  return true;
                });
          }};
}
