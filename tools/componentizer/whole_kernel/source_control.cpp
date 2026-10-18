// SPDX-License-Identifier: GPL-2.0-only
// A late audit cannot recover control erased by LLVM's poison refinement.
#include "../component_link/undefined_operand.h"
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Module.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
using namespace llvm;
namespace {
struct SourceControl : PassInfoMixin<SourceControl> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    for (Function &function:module) if (!function.isDeclaration())
      for (Instruction &instruction:instructions(function)) {
        auto reason=component_link::undefinedOperand(instruction);
        if (StringRef(reason).ends_with("_control"))
          module.getContext().emitError(Twine("source-control: ")+
              function.getName()+": "+reason);
      }
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-source-control",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback(
        [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
          if (name!="ebpfos-source-control")return false;
          passes.addPass(SourceControl());return true;
        });
    }};
}
