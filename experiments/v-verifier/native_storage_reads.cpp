// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic LLVM pass; the measured trial added zero admissions.
#define llvmGetPassPluginInfo ebpfosTypeAnalysisPluginInfo
#include "../../tools/componentizer/btf_type_pass.cpp"
#undef llvmGetPassPluginInfo
#include "native_storage_reads.h"
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-native-storage-read-experiment",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback(
        [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
          if(name!="ebpfos-btf-native-storage-reads")return false;
          passes.addPass(NativeStorageReads());return true;
        });
    }};
}
