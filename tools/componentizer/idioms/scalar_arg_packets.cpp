// SPDX-License-Identifier: GPL-2.0-only
#include "scalar_arg_packet_lowering.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "scalar-arg-packets", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &manager,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-scalar-arg-packets" &&
            name != "ebpfos-retained-address-packets") return false;
        manager.addPass(ebpfos::scalar_packets_detail::ScalarPackets(
            name == "ebpfos-retained-address-packets")); return true;
      });
    }};
}
