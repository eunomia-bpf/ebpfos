// SPDX-License-Identifier: GPL-2.0-only
// Expose compiler-emitted native binding storage to its generic kernel owner.
#include "route_btf.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
using namespace llvm;
namespace {
struct Registry : PassInfoMixin<Registry> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    auto &context = module.getContext();
    auto *pointer = PointerType::getUnqual(context);
    // runtime/cohort_bindings.c: name, slot, counters, native BTF ID, role.
    auto *shape = StructType::get(context, {pointer, pointer, pointer, pointer,
                                          pointer, Type::getInt64Ty(context)});
    bool changed = false;
    for (auto &function : module) {
      auto *binding = function.getMetadata("ebpfos.route.native_binding");
      if (!binding) continue;
      auto source = cast<MDString>(binding->getOperand(2))->getString();
      auto suffix = ebpfos::digest(source);
      auto recordName = "ebpfos_binding_record_" + suffix;
      if (module.getNamedValue(recordName)) continue;
      SmallVector<Constant *> values;
      IRBuilder<> builder(context);
      values.push_back(builder.CreateGlobalStringPtr(source, "", 0, &module));
      for (auto prefix : {"ebpfos_slot_", "ebpfos_compiled_", "ebpfos_fallback_",
                          "ebpfos_native_btf_id_"}) {
        auto *value = module.getNamedValue(std::string(prefix) + suffix);
        if (!value) report_fatal_error("native_registry_missing_binding_storage");
        values.push_back(value);
      }
      values.push_back(mdconst::extract<ConstantInt>(binding->getOperand(3)));
      // Weak and strong native implementations have identical binding
      // metadata. Retain one record; its relocations select strong storage.
      auto *record = new GlobalVariable(module, shape, true, GlobalValue::LinkOnceODRLinkage,
                                       ConstantStruct::get(shape, values), recordName);
      record->setComdat(module.getOrInsertComdat(recordName));
      record->setSection("ebpfos_native_bindings");
      record->setAlignment(Align(8));
      appendToUsed(module, {record});
      changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-route-registry", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineStartEPCallback([](ModulePassManager &pm, OptimizationLevel) {
        const char *enabled = std::getenv("EBPFOS_ROUTE_TYPED_NATIVE");
        if (enabled && StringRef(enabled) == "1") pm.addPass(Registry());
      });
      builder.registerPipelineParsingCallback(
        [](StringRef name, ModulePassManager &pm, ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-route-native-registry") return false;
          pm.addPass(Registry()); return true;
        });
    }};
}
