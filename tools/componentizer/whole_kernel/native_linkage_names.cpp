// SPDX-License-Identifier: GPL-2.0-only
// Keep native linkage names and original boot captures for compiled readers.
#include "../native_linkage_metadata.h"
#include "../component_link/parameter_debug.h"
#include "../plan/runtime_capture.h"
#include "sleepable_tags.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/ToolOutputFile.h"
#include <cstdlib>
using namespace llvm;
namespace {
struct NativeSymbolNames : PassInfoMixin<NativeSymbolNames> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    return ebpfos::retainNativeLinkageNames(module) ?
        PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
struct NativeLinkageNames : PassInfoMixin<NativeLinkageNames> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    bool changed=runtime_capture::lowerInitializers(module,true)!=0;
    for(Function &function:module)
      changed|=component_link::normalizePrivateParameters(function);
    changed|=ebpfos::retainNativeLinkageNames(module);
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
// B1: the safe policy's sleepable classification. Runs at the end of the
// native LTO pipeline, after inlining decisions are final, so the decl tag
// on each surviving function body names the blocking reachability it kept.
struct SleepableTags : PassInfoMixin<SleepableTags> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    return ebpfos::sleepable_tags::markSleepableFunctions(module) ?
        PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
// The eBPF compiler must start from the same configured source as native
// code. sizeof and pointer strides may already be constants here: they
// cannot be recovered by relocating field accesses in an older module.
// Capture only the final full-LTO module, after the native preparation
// passes, rather than publishing one frontend unit or all lld temporaries.
struct NativeSource : PassInfoMixin<NativeSource> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_NATIVE_SOURCE_IR");
    if(!path || !*path)return PreservedAnalyses::all();
    // Final links add data-only units such as version-timestamp.o. They
    // cannot replace the earlier function-body source capture.
    if(llvm::none_of(module,[](const Function &f){return !f.isDeclaration();}))
      return PreservedAnalyses::all();
    std::error_code error;
    ToolOutputFile output(path,error,sys::fs::OF_None);
    if(error)report_fatal_error(Twine("cannot write native source IR: ")+error.message());
    WriteBitcodeToFile(module,output.os());
    output.os().flush();
    if(output.os().has_error())report_fatal_error("cannot write native source IR");
    output.keep();
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"native-linkage-names",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerOptimizerLastEPCallback(
        [](ModulePassManager &passes,OptimizationLevel){passes.addPass(NativeSymbolNames());});
      builder.registerFullLinkTimeOptimizationLastEPCallback(
        [](ModulePassManager &passes,OptimizationLevel){
          passes.addPass(NativeLinkageNames());
          passes.addPass(SleepableTags());
          passes.addPass(NativeSource());
        });
      builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if(name=="wk-native-symbol-names")passes.addPass(NativeSymbolNames());
        else if(name=="wk-native-linkage-names")passes.addPass(NativeLinkageNames());
        else if(name=="wk-sleepable-tags")passes.addPass(SleepableTags());
        else return false;
        return true;
      });
    }};
}
