// SPDX-License-Identifier: GPL-2.0-only
// Describe scalar storage declared in linked IR but defined by assembly.
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;

namespace {
struct NativeVariableDebug : PassInfoMixin<NativeVariableDebug> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    auto units = module.debug_compile_units();
    if (units.empty()) return PreservedAnalyses::all();
    auto *unit = *units.begin();
    DIBuilder debug(module, false, unit);
    unsigned described = 0;
    for (GlobalVariable &global : module.globals()) {
      // At full-link time, a C definition is no longer a declaration. Emitting
      // this at a per-file extension point would conflict with its real DWARF.
      if (!global.isDeclaration() || global.use_empty() ||
          global.getName().starts_with("llvm.") || global.isThreadLocal())
        continue;
      auto *integer = dyn_cast<IntegerType>(global.getValueType());
      if (!integer) continue; // Opaque pointers cannot supply a pointee type.
      unsigned bits = integer->getBitWidth();
      if (bits != 8 && bits != 16 && bits != 32 && bits != 64) continue;
      SmallVector<DIGlobalVariableExpression *> descriptions;
      global.getDebugInfo(descriptions);
      if (!descriptions.empty()) continue;
      // LLVM integers are signless bit storage, not an inferred C spelling.
      // pahole still requires a final ELF allocation at this address/size;
      // scalar aliases need an exact same-address backing allocation.
      auto *type = debug.createBasicType("__ebpfos_llvm_scalar_i" + std::to_string(bits),
                                        bits, dwarf::DW_ATE_unsigned);
      global.addDebugInfo(debug.createGlobalVariableExpression(
          unit, global.getName(), global.getName(), unit->getFile(), 0, type,
          false, true));
      ++described;
    }
    debug.finalize();
    errs() << "native_variable_debug scalar_declarations=" << described << '\n';
    return described ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-native-variable-debug", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            // Deliberately no per-file or ThinLTO callback: only the full
            // linked module can distinguish C definitions from assembly.
            builder.registerFullLinkTimeOptimizationLastEPCallback(
                [](ModulePassManager &pm, OptimizationLevel) {
                  pm.addPass(NativeVariableDebug{});
                });
          }};
}
