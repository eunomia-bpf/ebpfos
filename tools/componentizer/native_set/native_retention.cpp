// SPDX-License-Identifier: GPL-2.0-only
// Keep declared native entries callable with their original source C ABI.
// The initialized address table prevents native IPO from dropping argument
// slots. It adds no call, body adapter, dispatcher or executed check.
#include "native_boundary_addresses.h"
#include "native_memory_contracts.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/Path.h"
#include <cstdlib>

using namespace llvm;
namespace {
struct NativeRetention : PassInfoMixin<NativeRetention> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_NATIVE_SET");
    const char *owners = std::getenv("EBPFOS_NATIVE_OWNERS");
    if (!path || !owners)
      report_fatal_error("native retention requires EBPFOS_NATIVE_SET and EBPFOS_NATIVE_OWNERS");
    auto bytes = MemoryBuffer::getFile(owners);
    if (!bytes) report_fatal_error("cannot read original native entry owners");
    auto parsed = json::parse((*bytes)->getBuffer());
    if (!parsed) report_fatal_error(Twine(toString(parsed.takeError())));
    auto *rows = parsed->getAsArray();
    if (!rows) report_fatal_error("native entry owners must be an inventory array");
    std::map<std::string, const json::Object *> identities;
    for (const auto &value : *rows) {
      auto *row = value.getAsObject();
      auto name = row ? row->getString("native_symbol") : std::nullopt;
      if (!name || !identities.emplace(name->str(), row).second)
        report_fatal_error("native entry owners have a missing or duplicate symbol");
    }
    auto file = [&](const DIFile *source) {
      if (!source) return std::string();
      SmallString<256> name;
      if (!sys::path::is_absolute(source->getFilename())) name = source->getDirectory();
      sys::path::append(name, source->getFilename()); sys::path::remove_dots(name, true);
      StringRef spelling(name);
      const char *tree = std::getenv("EBPFOS_NATIVE_SOURCE_TREE");
      const char *reference = std::getenv("EBPFOS_NATIVE_REFERENCE_TREE");
      if (tree && reference && spelling.consume_front(tree) && spelling.starts_with("/"))
        return std::string(reference) + spelling.str();
      return name.str().str();
    };
    auto selected = ebpfos::native_set::read(path);
    for (auto at = selected.entries.begin(); at != selected.entries.end();) {
      auto *function = module.getFunction(at->first);
      auto *scope = function ? function->getSubprogram() : nullptr;
      auto found = identities.find(at->first);
      auto *owner = found == identities.end() ? nullptr : found->second;
      // Header-local copies share a spelling. Retaining all of them creates
      // ambiguous FUNC records; retain only the original definition's unit.
      bool same = scope && owner && scope->getUnit() &&
          owner->getString("source_file") == file(scope->getFile()) &&
          owner->getString("source_unit") == file(scope->getUnit()->getFile()) &&
          owner->getInteger("source_line") == int64_t(scope->getLine()) &&
          owner->getString("source_name") == scope->getName();
      if (!same) at = selected.entries.erase(at); else ++at;
    }
    auto count = ebpfos::native_set::nativeBoundaryAddresses(
        module, selected);
    if (count) errs() << "native C entries retained: " << count << '\n';
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct NativeMemoryContracts : PassInfoMixin<NativeMemoryContracts> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return ebpfos::native_set::inferNativeMemoryContracts(module) ?
        PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-native-retention", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &passes, OptimizationLevel) {
              passes.addPass(NativeMemoryContracts());
            });
        builder.registerPipelineStartEPCallback(
            [](ModulePassManager &passes, OptimizationLevel) {
              passes.addPass(NativeRetention());
            });
      }};
}
