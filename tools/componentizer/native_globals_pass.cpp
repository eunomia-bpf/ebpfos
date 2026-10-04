// SPDX-License-Identifier: GPL-2.0-only
// Bind native linker-section state to its live, typed kernel symbol.
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <fstream>
#include <map>
#include <string>

using namespace llvm;
namespace {
bool loaderSection(StringRef section) {
  return section == ".maps" || section == "maps" || section == "license" ||
         section == ".ksyms" || section.starts_with(".data") ||
         section.starts_with(".rodata") || section.starts_with(".bss") ||
         section.starts_with("llvm.");
}

struct NativeGlobals : PassInfoMixin<NativeGlobals> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_NATIVE_ADDRESSES");
    if (!path) report_fatal_error("native globals need matching-image symbol identities");
    std::ifstream input(path);
    if (!input) report_fatal_error("cannot read native global symbol identities");
    std::map<std::string, uint64_t> addresses;
    std::string name, hex;
    while (input >> name >> hex) {
      size_t parsed = 0;
      uint64_t address = std::stoull(hex, &parsed, 16);
      if (parsed != hex.size()) report_fatal_error("invalid native symbol address");
      auto [entry, inserted] = addresses.emplace(name, address);
      if (!inserted && entry->second != address)
        report_fatal_error("ambiguous native symbol address");
    }
    DIBuilder debug(module, true);
    bool changed = false;
    for (GlobalVariable &global : module.globals()) {
      if (!global.hasInitializer() || !global.hasSection() ||
          loaderSection(global.getSection())) continue;
      // LLVM explicitly permits constant merging when address identity is
      // insignificant. Such literals are component data, not shared state.
      if (global.isConstant() && global.hasGlobalUnnamedAddr()) {
        errs() << "native_global_constant\t" << global.getName() << '\t'
               << global.getSection() << '\n';
        global.setSection(".rodata");
        changed = true;
        continue;
      }
      if (!addresses.count(global.getName().str())) {
        errs() << "native_global_unresolved\t" << global.getName() << '\t'
               << global.getSection() << '\n';
        continue;
      }
      SmallVector<DIGlobalVariableExpression *, 2> descriptions;
      global.getDebugInfo(descriptions);
      if (descriptions.empty()) {
        errs() << "native_global_untyped\t" << global.getName() << '\n';
        continue;
      }
      errs() << "native_global_import\t" << global.getName() << '\t'
             << global.getSection() << '\n';
      global.eraseMetadata(LLVMContext::MD_dbg);
      for (auto *description : descriptions) {
        auto *variable = description->getVariable();
        global.addDebugInfo(debug.createGlobalVariableExpression(
            variable->getScope(), global.getName(), global.getName(),
            variable->getFile(), variable->getLine(), variable->getType(),
            false, false, description->getExpression()));
      }
      global.setInitializer(nullptr);
      global.setLinkage(GlobalValue::ExternalLinkage);
      global.setVisibility(GlobalValue::DefaultVisibility);
      global.setDSOLocal(false);
      global.setUnnamedAddr(GlobalValue::UnnamedAddr::None);
      global.setComdat(nullptr);
      global.setSection(".ksyms");
      changed = true;
    }
    debug.finalize();
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-native-globals", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-native-globals") return false;
                  passes.addPass(NativeGlobals());
                  return true;
                });
          }};
}
