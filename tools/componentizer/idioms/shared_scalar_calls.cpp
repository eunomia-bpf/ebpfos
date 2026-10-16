// SPDX-License-Identifier: GPL-2.0-only
#include "narrow_bit_search.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Passes/PassBuilder.h"
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo(){
 return {LLVM_PLUGIN_API_VERSION,"shared-scalar-calls",LLVM_VERSION_STRING,
 [](llvm::PassBuilder &builder){builder.registerPipelineParsingCallback(
 [](llvm::StringRef name,llvm::ModulePassManager &passes,llvm::ArrayRef<llvm::PassBuilder::PipelineElement>){
  if(name!="ebpfos-share-scalar-calls")return false;passes.addPass(ebpfos::SharedScalarCalls());return true;
 });}};
}
