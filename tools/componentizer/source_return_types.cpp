// SPDX-License-Identifier: GPL-2.0-only
#include "btf/source_return_types.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct SourceReturns : PassInfoMixin<SourceReturns> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned count = ebpfos::carrySourceReturnTypes(module);
    if (verifyModule(module, &errs())) report_fatal_error("invalid source return type carrier");
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-source-return-types", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineStartEPCallback([](ModulePassManager &passes, OptimizationLevel) {
        passes.addPass(SourceReturns());
      });
      builder.registerPipelineParsingCallback(
        [](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-source-return-types") return false;
          passes.addPass(SourceReturns()); return true;
        });
    }};
}
