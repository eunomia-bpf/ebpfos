// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap/compiler use of libbpf's standard BPF static linker.
#include <bpf/libbpf.h>
#include "../../ownership/btf_model.h"
#include <cstdio>
#include <memory>
#include <set>
#include <vector>

// Match the source callable contract before ordinary ELF relocation. libbpf
// supplies ELF linking; the project's BTF model supplies type-version policy.
static std::string checkImports(int count, char **paths)
{
 struct Definition { unsigned object; std::string contract; };
 std::vector<std::unique_ptr<e2::BtfModel>> inputs;
 std::map<std::string, std::vector<Definition>> definitions;
 struct Import { std::string symbol, contract; };
 std::vector<Import> imports;
 std::set<std::string> kernelImports;
 for (int object = 0; object < count; ++object) {
  inputs.emplace_back(std::make_unique<e2::BtfModel>(paths[object]));
  auto &model = *inputs.back();
  // Clang records __ksym functions as extern FUNC entries in .ksyms.
  // Leave these relocations for libbpf and the kernel's kfunc contracts;
  // an ordinary unresolved component import must still have a provider.
  std::set<unsigned> kernelFunctions;
  for (unsigned id = 1; id < model.typeCount(); ++id) {
   auto *type = model.type(id);
   if (!btf_is_datasec(type) || model.name(id) != ".ksyms") continue;
   auto *entries = btf_var_secinfos(type);
   for (unsigned i = 0; i < btf_vlen(type); ++i) {
    auto *function = model.type(entries[i].type);
    if (btf_is_func(function) && btf_vlen(function) == BTF_FUNC_EXTERN)
     kernelFunctions.insert(entries[i].type);
   }
  }
  for (unsigned id = 1; id < model.typeCount(); ++id) {
   auto *type = model.type(id);
   if (!btf_is_func(type) || btf_vlen(type) == BTF_FUNC_STATIC) continue;
   std::string symbol = model.name(id), contract;
   if (kernelFunctions.count(id)) {
    kernelImports.insert(symbol);
    continue;
   }
   for (const auto &record : model.functions.at(symbol)) {
    auto prototype = record.getString("canonical_prototype");
    auto *versions = record.getObject("type_versions");
    if (!prototype || prototype->empty() || !versions)
     return "incomplete callable contract: "+symbol;
    for (const auto &version : *versions)
     if (!version.second.getAsString() || version.second.getAsString()->empty())
      return "ambiguous interface layout: "+symbol+":"+version.first.str();
    auto current = prototype->str()+"\n"+e2::canonical(llvm::json::Object(*versions));
    if (!contract.empty() && contract != current)
     return "ambiguous callable contract: "+symbol;
    contract = std::move(current);
   }
   if (btf_vlen(type) == BTF_FUNC_EXTERN) imports.push_back({symbol, contract});
   else {
    auto &exports = definitions[symbol];
    // Multiple BTF records in one ELF describe one symbol definition.
    if (exports.empty() || exports.back().object != (unsigned)object)
     exports.push_back({(unsigned)object, contract});
   }
  }
 }
 for (const auto &symbol : kernelImports)
  if (definitions.count(symbol))
   return "kernel import also has a compiled definition: "+symbol;
 for (auto &required : imports) {
  auto &exports = definitions[required.symbol];
  if (exports.size() != 1)
   return "missing or ambiguous compiled export: "+required.symbol;
  if (exports[0].contract != required.contract)
   return "incompatible prototype or type version: "+required.symbol;
 }
 return {};
}
int main(int argc, char **argv)
{
 if (argc < 4) { fprintf(stderr, "usage: elf-link OUTPUT.o INPUT.o INPUT.o ...\n"); return 2; }
 auto contractError = checkImports(argc-2, argv+2);
 if (!contractError.empty()) { fprintf(stderr, "%s\n", contractError.c_str()); return 1; }
 auto *linker = bpf_linker__new(argv[1], nullptr);
 if (libbpf_get_error(linker)) return 1;
 int error = 0;
 for (int i = 2; i < argc && !error; ++i) error = bpf_linker__add_file(linker, argv[i], nullptr);
 if (!error) error = bpf_linker__finalize(linker);
 bpf_linker__free(linker);
 return error ? 1 : 0;
}
