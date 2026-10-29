// SPDX-License-Identifier: GPL-2.0-only
// Keep native linkage names and original boot captures for compiled readers.
#include "../debug_linkage.h"
#include "../plan/runtime_capture.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct NativeLinkageNames : PassInfoMixin<NativeLinkageNames> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    bool changed=runtime_capture::lowerInitializers(module,true)!=0;
    for (Function &function:module) {
      auto *scope=function.getSubprogram();
      if (function.isDeclaration() || !scope || scope->getLinkageName()==function.getName()) continue;
      auto *replacement=DISubprogram::getDistinct(module.getContext(),scope->getScope(),
          scope->getName(),function.getName(),scope->getFile(),scope->getLine(),scope->getType(),
          scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
          scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),
          scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),
          scope->getAnnotations(),scope->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(function,replacement);changed=true;
    }
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"native-linkage-names",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerFullLinkTimeOptimizationLastEPCallback(
        [](ModulePassManager &passes,OptimizationLevel){passes.addPass(NativeLinkageNames());});
      builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if(name!="wk-native-linkage-names")return false;
        passes.addPass(NativeLinkageNames());return true;
      });
    }};
}
