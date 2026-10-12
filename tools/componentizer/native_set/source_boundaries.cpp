// SPDX-License-Identifier: GPL-2.0-only
// Preserve declared C call boundaries before source optimization in the eBPF
// preparation build. The ordinary native image does not use this plugin.
// This does not import a function: the later NativeSet pass still checks the
// matching image FUNC_PROTO, contracts and outgoing calls before importing it.
#include "declarations.h"
#include "llvm/IR/Attributes.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>

using namespace llvm;

namespace {
struct NativeSourceBoundaries : PassInfoMixin<NativeSourceBoundaries> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_NATIVE_SET");
    if (!path)
      return PreservedAnalyses::all();
    auto list = ebpfos::native_set::read(path);
    unsigned retained = 0;
    for (const auto &entry : list.sources) {
      auto *function = module.getFunction(entry.first);
      if (!function || function->isDeclaration())
        continue;
      bool changed = function->hasFnAttribute(Attribute::AlwaysInline) ||
                     !function->hasFnAttribute(Attribute::NoInline);
      function->removeFnAttr(Attribute::AlwaysInline);
      function->addFnAttr(Attribute::NoInline);
      retained += changed;
    }
    if (!retained)
      return PreservedAnalyses::all();
    errs() << "ebpfos-native-source: retained " << retained
           << " original definitions\n";
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-native-source", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  passes.addPass(NativeSourceBoundaries());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-native-source")
                    return false;
                  passes.addPass(NativeSourceBoundaries());
                  return true;
                });
          }};
}
