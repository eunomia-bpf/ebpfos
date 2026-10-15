// SPDX-License-Identifier: GPL-2.0-only
#include "typed_kernel_globals.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include <cstdlib>
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf_storage_types.h"
namespace {
struct KernelGlobalStorage : PassInfoMixin<KernelGlobalStorage> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("kernel storage requires matching-image BTF");
    ImageTypes types(path,module.getDataLayout());
    if(!types.image.data)report_fatal_error(Twine(types.image.error));
    // Legacy images lack the scalar/pointer storage representation. Preserve
    // their recorded recipes; the typed image enables this mechanism once
    // for every source unit, without a per-function selection or allowlist.
    if(!ebpfos::native_set::hasKernelStorageViews(types.image)) {
      outs()<<"{\"native_kernel_storage\":false}\n";
      return PreservedAnalyses::all();
    }
    auto bindings=ebpfos::native_set::importTypedKernelGlobals(module,types,path,
        [&](Type *value,unsigned id){return x86_effects::matchesStorage(types,value,id);});
    auto failures=ebpfos::native_set::unboundKernelStorage(module);
    bool incomplete=!failures.empty();
    outs()<<json::Value(json::Object{{"native_kernel_storage",true},
        {"bindings",std::move(bindings)}})<<'\n';
    outs().flush();
    if(incomplete) {
      errs()<<json::Value(json::Object{{"unbound_kernel_storage",std::move(failures)}})<<'\n';
      report_fatal_error("live Linux allocation lacks real kernel storage");
    }
    if(verifyModule(module,&errs()))report_fatal_error("invalid kernel storage binding");
    return PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-kernel-global-storage",LLVM_VERSION_STRING,
      [](PassBuilder &builder){builder.registerPipelineParsingCallback(
        [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>){
          if(name!="ebpfos-native-kernel-globals")return false;
          passes.addPass(KernelGlobalStorage());return true;
        });}};
}
