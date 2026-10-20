// SPDX-License-Identifier: GPL-2.0-only
// Test-only exposure of the preparation analysis for retained module fixtures.
#include "source_callable_abi.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct Retain : PassInfoMixin<Retain> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned count = ebpfos::retainSourceCallableRegisters(module);
    for (auto &function : module)
      if (ebpfos::fixedSourceCallable(function))
        errs()<<"SOURCE_CALLABLE "<<function.getName()<<'\n';
    errs()<<"SOURCE_CALLABLE_COUNT "<<count<<'\n';
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"test-source-callable","1",[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
                                               ArrayRef<PassBuilder::PipelineElement>) {
      if(name!="test-source-callable")return false;
      passes.addPass(Retain());return true;
    });
  }};
}
