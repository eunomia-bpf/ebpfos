// SPDX-License-Identifier: GPL-2.0-only
// Read-only inline-scope inventory. Missing debug scopes never exclude owners.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <climits>
#include <cstdint>
#include <cstdlib>
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace llvm;
namespace {
std::string file(const DIFile *value) {
  if (!value) return "";
  StringRef name = value->getFilename();
  if (name.starts_with("/") || value->getDirectory().empty()) return name.str();
  return (value->getDirectory() + "/" + name).str();
}
json::Array names(const std::set<std::string> &values) {
  json::Array result;
  for (const auto &value : values) result.push_back(value);
  return result;
}
struct Observation {
  uint64_t instructions = 0;
  unsigned minDepth = UINT_MAX, maxDepth = 0;
};
struct Source {
  const DISubprogram *scope;
  std::map<std::string, Observation> owners;
};
struct Census : PassInfoMixin<Census> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_INLINE_OWNERS_OUT");
    if (!path) report_fatal_error("inline-owner census needs EBPFOS_INLINE_OWNERS_OUT");
    std::map<const DISubprogram *, std::set<std::string>> definitions;
    for (const Function &function : module)
      if (!function.isDeclaration() && function.getSubprogram())
        definitions[function.getSubprogram()].insert(function.getName().str());
    std::map<const DISubprogram *, unsigned> ids;
    std::vector<Source> sources;
    json::Array functions;
    uint64_t total = 0, noLocation = 0, inlineInstructions = 0;
    uint64_t missingScope = 0, outerMismatch = 0;
    for (const Function &function : module) {
      if (function.isDeclaration()) continue;
      uint64_t count = 0, missing = 0, inlined = 0, unnamed = 0, mismatch = 0;
      unsigned maxDepth = 0;
      std::set<unsigned> observed;
      for (const Instruction &instruction : instructions(function)) {
        if (isa<DbgInfoIntrinsic>(instruction)) continue;
        ++count;
        const DILocation *location = instruction.getDebugLoc().get();
        if (!location) { ++missing; continue; }
        std::vector<const DISubprogram *> chain;
        while (location->getInlinedAt()) {
          chain.push_back(location->getScope()->getSubprogram());
          location = location->getInlinedAt();
        }
        if (location->getScope()->getSubprogram() != function.getSubprogram()) ++mismatch;
        if (chain.empty()) continue;
        ++inlined;
        maxDepth = std::max(maxDepth, unsigned(chain.size()));
        // Count an instruction once per source, while retaining recursive depths.
        std::map<unsigned, std::pair<unsigned, unsigned>> perInstruction;
        for (unsigned index = 0; index < chain.size(); ++index) {
          const DISubprogram *scope = chain[index];
          if (!scope || (scope->getName().empty() && scope->getLinkageName().empty())) {
            ++unnamed; continue;
          }
          auto inserted = ids.emplace(scope, sources.size());
          if (inserted.second) sources.push_back({scope, {}});
          unsigned id = inserted.first->second, depth = chain.size() - index;
          observed.insert(id);
          auto item = perInstruction.emplace(id, std::make_pair(depth, depth));
          item.first->second.first = std::min(item.first->second.first, depth);
          item.first->second.second = std::max(item.first->second.second, depth);
        }
        for (const auto &item : perInstruction) {
          auto &owner = sources[item.first].owners[function.getName().str()];
          ++owner.instructions;
          owner.minDepth = std::min(owner.minDepth, item.second.first);
          owner.maxDepth = std::max(owner.maxDepth, item.second.second);
        }
      }
      json::Array sourceIds;
      for (unsigned id : observed) sourceIds.push_back(id);
      functions.push_back(json::Object{{"function", function.getName().str()},
          {"instructions", count}, {"without_location", missing},
          {"with_inline_chain", inlined}, {"unnamed_inline_scopes", unnamed},
          {"outer_scope_mismatch", mismatch}, {"max_inline_depth", maxDepth},
          {"observed_source_ids", std::move(sourceIds)}});
      total += count; noLocation += missing; inlineInstructions += inlined;
      missingScope += unnamed; outerMismatch += mismatch;
    }
    json::Array rows;
    for (unsigned id = 0; id < sources.size(); ++id) {
      const auto &source = sources[id];
      const DISubprogram *scope = source.scope;
      json::Array owners;
      for (const auto &owner : source.owners)
        owners.push_back(json::Object{{"function", owner.first},
            {"instructions", owner.second.instructions},
            {"min_depth", owner.second.minDepth}, {"max_depth", owner.second.maxDepth}});
      rows.push_back(json::Object{{"id", id}, {"name", scope->getName().str()},
          {"linkage_name", scope->getLinkageName().str()}, {"file", file(scope->getFile())},
          {"line", scope->getLine()}, {"unit", file(scope->getUnit() ? scope->getUnit()->getFile() : nullptr)},
          {"scope_definition_functions", names(definitions[scope])}, {"owners", std::move(owners)}});
    }
    json::Object report{{"schema", 1}, {"instructions", total},
        {"without_location", noLocation}, {"with_inline_chain", inlineInstructions},
        {"unnamed_inline_scopes", missingScope}, {"outer_scope_mismatch", outerMismatch},
        {"sources", std::move(rows)}, {"functions", std::move(functions)},
        {"scope", "Observed inline debug scopes only; never a complete owner, layout-user, call-frequency or live-frame inventory."}};
    std::error_code error;
    raw_fd_ostream output(path, error);
    if (error) report_fatal_error("cannot write inline-owner census");
    output << formatv("{0:2}\n", json::Value(std::move(report)));
    return PreservedAnalyses::all();
  }
};
} // namespace
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-inline-owner-census", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
            ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-inline-owner-census") return false;
          passes.addPass(Census()); return true;
        });
      }};
}
