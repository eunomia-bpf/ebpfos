#define llvmGetPassPluginInfo originalStackRecordPluginInfo
#include "../../../tools/componentizer/idioms/stack_record_choices.cpp"
#undef llvmGetPassPluginInfo
namespace {
struct UnitCacheFixture : PassInfoMixin<UnitCacheFixture> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto preserved = StackRecordChoices().run(function, analyses);
    if (SPEED_UNIT_EDIT)
      for (BasicBlock &block:function) for (Instruction &instruction:block)
        if (auto *call=dyn_cast<CallBase>(&instruction))
          if (!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic()) {
            function.getParent()->addModuleFlag(Module::Warning,"speed.unit-cache-fixture",1);
            return PreservedAnalyses::none();
          }
    return preserved;
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"speed-unit-cache-fixture",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,FunctionPassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if(name!="ebpfos-stack-record-choices")return false;
        passes.addPass(UnitCacheFixture());return true;
      });}};
}
