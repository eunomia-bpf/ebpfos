// SPDX-License-Identifier: GPL-2.0-only
#include "native_symbol_relocations.h"
#include "source_static_functions.h"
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
    // Storage needs the executable's allocation and DWARF records as well as
    // its BTF. A detached type graph alone has no local-symbol inventory.
    // Read all binding facts from the explicitly supplied native image;
    // other compiler passes can keep using the detached type input.
    const char *path=std::getenv("EBPFOS_NATIVE_IMAGE");
    if(!path || !*path)path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)path="";
    ebpfos::native_set::bindSourceStaticFunctions(module,path);
    auto bindings=ebpfos::native_set::importKernelStorage(module,path,
        [&](ImageTypes &types,Type *value,unsigned id){return x86_effects::matchesStorage(types,value,id);});
    outs()<<json::Value(json::Object{{"native_kernel_storage",true},
        {"bindings",std::move(bindings)}})<<'\n';
    outs().flush();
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
