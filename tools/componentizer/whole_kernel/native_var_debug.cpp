// SPDX-License-Identifier: GPL-2.0-only
// Describe real scalar storage missing debug metadata or narrowed by LTO.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;

namespace {
static DIBasicType *scalarType(DIType *type) {
  while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    unsigned tag=derived->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type &&
        tag!=dwarf::DW_TAG_atomic_type) return nullptr;
    type=derived->getBaseType();
  }
  auto *basic=dyn_cast_or_null<DIBasicType>(type);
  if (!basic) return nullptr;
  unsigned encoding=basic->getEncoding();
  return encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
         encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char ||
         encoding==dwarf::DW_ATE_boolean ? basic : nullptr;
}

struct NativeVariableDebug : PassInfoMixin<NativeVariableDebug> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    auto units = module.debug_compile_units();
    if (units.empty()) return PreservedAnalyses::all();
    auto *unit = *units.begin();
    DIBuilder debug(module, false, unit);
    unsigned described = 0, narrowed = 0;
    SmallPtrSet<DIGlobalVariableExpression *,8> replaced;
    for (GlobalVariable &global : module.globals()) {
      // At full-link time, a C definition is no longer a declaration. Emitting
      // this at a per-file extension point would conflict with its real DWARF.
      if (global.use_empty() ||
          global.getName().starts_with("llvm.") || global.isThreadLocal())
        continue;
      auto *integer = dyn_cast<IntegerType>(global.getValueType());
      if (!integer) continue; // Opaque pointers cannot supply a pointee type.
      unsigned bits = integer->getBitWidth();
      if (bits != 1 && bits != 8 && bits != 16 && bits != 32 && bits != 64) continue;
      SmallVector<DIGlobalVariableExpression *> descriptions;
      global.getDebugInfo(descriptions);
      if (!global.isDeclaration()) {
        if (descriptions.size()!=1) continue;
        auto *expression=descriptions.front();
        auto *variable=expression->getVariable();
        auto *source=scalarType(variable->getType());
        unsigned storage=module.getDataLayout().getTypeAllocSizeInBits(integer).getFixedValue();
        if (!source || source->getSizeInBits()<=storage ||
            source->getSizeInBits()>64 || expression->getExpression()->getFragmentInfo()) continue;
        // GlobalOpt can encode a C integer's states in one byte and retain a
        // DWARF value-reconstruction expression. VAR describes the allocated
        // storage, not that reconstructed source value or its former extent.
        auto *type=debug.createBasicType("__ebpfos_llvm_scalar_i"+std::to_string(storage),
                                        storage,dwarf::DW_ATE_unsigned);
        replaced.insert(expression);
        global.eraseMetadata(LLVMContext::MD_dbg);
        global.addDebugInfo(debug.createGlobalVariableExpression(
            variable->getScope(),global.getName(),global.getName(),
            variable->getFile(),variable->getLine(),type,variable->isLocalToUnit(),true));
        ++narrowed;
        continue;
      }
      if (bits==1) continue;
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
    for (auto *cu : module.debug_compile_units()) {
      SmallVector<Metadata *,16> retained;
      for (auto *expression:cu->getGlobalVariables())
        if (!replaced.count(expression)) retained.push_back(expression);
      cu->replaceGlobalVariables(DIGlobalVariableExpressionArray(debug.getOrCreateArray(retained)));
    }
    debug.finalize();
    errs() << "native_variable_debug scalar_declarations=" << described
           << " narrowed_scalar_definitions=" << narrowed << '\n';
    return described || narrowed ? PreservedAnalyses::none() : PreservedAnalyses::all();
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
