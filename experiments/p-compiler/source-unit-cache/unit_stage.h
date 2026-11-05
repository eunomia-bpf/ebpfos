#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct UnitCacheFixture : PassInfoMixin<UnitCacheFixture> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (SPEED_UNIT_EDIT)
      for (Function &function:module) for (BasicBlock &block:function)
        for (Instruction &instruction:block)
          if (auto *call=dyn_cast<CallBase>(&instruction))
            if (!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic()) {
              module.addModuleFlag(Module::Warning,"speed.unit-cache-fixture",1);
              return PreservedAnalyses::none();
            }
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"speed-unit-cache-fixture",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if(name!="ebpfos-source-control")return false;
        passes.addPass(UnitCacheFixture());return true;
      });}};
}
