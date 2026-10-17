// SPDX-License-Identifier: GPL-2.0-only
// Preserve declared C call boundaries before source optimization in the eBPF
// preparation build. The ordinary native image does not use this plugin.
// This does not import a function: the later NativeSet pass still checks the
// matching image FUNC_PROTO, contracts and outgoing calls before importing it.
#include "declarations.h"
#include "source_scope_calls.h"
#include "llvm/IR/Attributes.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <cstdlib>

using namespace llvm;

namespace {
struct NativeSourceBoundaries : PassInfoMixin<NativeSourceBoundaries> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_NATIVE_SET");
    if (!path)
      return PreservedAnalyses::all();
    auto list = ebpfos::native_set::read(path);
    unsigned scopes = ebpfos::native_set::lowerStockSourceScopes(module);
    unsigned retained = 0;
    SmallPtrSet<GlobalValue *, 16> used;
    SmallVector<GlobalValue *, 16> existing;
    collectUsedGlobalVariables(module, existing, true);
    used.insert(existing.begin(), existing.end());
    for (const auto &entry : list.sources) {
      auto *function = module.getFunction(entry.first);
      if (!function || function->isDeclaration())
        continue;
      bool changed = function->hasFnAttribute(Attribute::AlwaysInline) ||
                     !function->hasFnAttribute(Attribute::NoInline);
      function->removeFnAttr(Attribute::AlwaysInline);
      function->addFnAttr(Attribute::NoInline);
      // noinline alone still permits IPSCCP/DeadArgumentElimination to
      // specialize a constant call's ABI. Keep the original typed address
      // observable, just as Linux's native inline-body retention does.
      if (used.insert(function).second) {
        appendToCompilerUsed(module, {function});
        changed = true;
      }
      retained += changed;
    }
    if (!retained && !scopes)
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
