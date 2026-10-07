// SPDX-License-Identifier: GPL-2.0-only
// Read-only source contracts: qualifications are not verifier capabilities.
#include "../../tools/componentizer/btf_image.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <functional>
#include <map>
#include <set>
using namespace llvm;

// Keep pointer levels and tags in order. Stop at aggregate/array types: their
// contents do not qualify the variable itself. Cycles remain explicit.
static json::Object chain(const ebpfos::BTF &image, unsigned id) {
  json::Array records;
  std::set<unsigned> seen;
  unsigned pointers = 0, outerKind = 0;
  while (id && seen.insert(id).second) {
    const auto *type = image.type(id);
    if (!type) break;
    unsigned kind = btf_kind(type);
    records.push_back(json::Object{{"id", id}, {"kind", kind},
                                   {"name", image.name(id)}});
    bool qualifier = btf_is_mod(type) || btf_is_typedef(type) ||
                     btf_is_type_tag(type);
    if (!qualifier && !outerKind) outerKind = kind;
    if (btf_is_ptr(type)) ++pointers;
    else if (!qualifier) return json::Object{
        {"records", std::move(records)}, {"outer_kind", outerKind},
        {"pointer_levels", pointers}, {"termination", "type"}};
    id = type->type;
  }
  return json::Object{{"records", std::move(records)},
      {"outer_kind", outerKind}, {"pointer_levels", pointers},
      {"termination", id ? "cycle_or_missing" : "void"}};
}

int main(int argc, char **argv) {
  if (argc < 4) {
    errs() << "usage: type-contract-audit SOURCE.bc SOURCE.btf OUTPUT.json [ROOT ...]\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  ebpfos::BTF image(argv[2]);
  if (!image.data) { errs() << image.error << '\n'; return 1; }

  // Audit the original module, not llvm-extract's function-only projection:
  // that projection turns even defined global storage into declarations.
  SmallPtrSet<const GlobalValue *, 32> needed;
  SmallVector<const GlobalValue *, 32> work;
  std::function<void(const Value *)> dependency = [&](const Value *value) {
    if (auto *global = dyn_cast<GlobalValue>(value)) {
      if (needed.insert(global).second) work.push_back(global);
    } else if (auto *constant = dyn_cast<Constant>(value)) {
      for (const Use &operand : constant->operands()) dependency(operand.get());
    }
  };
  json::Array roots;
  for (int index = 4; index < argc; ++index) {
    auto *function = module->getFunction(argv[index]);
    if (!function || function->isDeclaration()) {
      errs() << "missing source root: " << argv[index] << '\n'; return 1;
    }
    roots.push_back(argv[index]);
    dependency(function);
  }
  while (!work.empty()) {
    const auto *value = work.pop_back_val();
    if (auto *function = dyn_cast<Function>(value)) {
      if (function->isDeclaration()) continue;
      for (const auto &instruction : instructions(function))
        for (const Use &operand : instruction.operands()) dependency(operand.get());
    } else if (auto *global = dyn_cast<GlobalVariable>(value)) {
      if (global->hasInitializer()) dependency(global->getInitializer());
    } else if (auto *alias = dyn_cast<GlobalAlias>(value)) {
      dependency(alias->getAliasee());
    }
  }

  std::map<unsigned, std::vector<std::string>> sections;
  std::map<std::string, unsigned> tags;
  unsigned typeTags = 0, declarationTags = 0;
  for (unsigned id = 1; id < btf__type_cnt(image.data); ++id) {
    const auto *type = image.type(id);
    if (btf_is_type_tag(type)) { ++typeTags; ++tags[image.name(id)]; }
    if (btf_is_decl_tag(type)) ++declarationTags;
    if (!btf_is_datasec(type)) continue;
    const auto *variables = btf_var_secinfos(type);
    for (unsigned slot = 0; slot < btf_vlen(type); ++slot)
      sections[variables[slot].type].push_back(image.name(id));
  }
  json::Object tagCounts;
  for (const auto &tag : tags) tagCounts[tag.first] = tag.second;

  json::Array globals;
  for (const auto &global : module->globals()) {
    // Unused extraction residue is not a dependency. Used declarations are
    // reported, not replaced or initialized by this analysis.
    if (global.use_empty() || (argc > 4 && !needed.contains(&global))) continue;
    json::Array declarations;
    for (unsigned id : image.find(BTF_KIND_VAR, global.getName())) {
      json::Array datasecs;
      bool perCPU = false;
      for (const auto &section : sections[id]) {
        datasecs.push_back(section);
        perCPU |= section == ".data..percpu";
      }
      unsigned object = image.type(id)->type;
      unsigned outer = image.strip(object);
      const auto *outerType = image.type(outer);
      declarations.push_back(json::Object{{"var_id", id},
          {"qualifications", chain(image, object)},
          {"datasecs", std::move(datasecs)}, {"percpu_datasec", perCPU},
          {"pointer_valued_slot", perCPU && outerType && btf_is_ptr(outerType)}});
    }
    globals.push_back(json::Object{{"name", global.getName()},
        {"external_storage", !global.hasInitializer()},
        {"btf_declarations", std::move(declarations)}});
  }

  json::Array assembly, functions;
  for (const auto &function : *module) {
    if (function.isIntrinsic() || (argc > 4 && !needed.contains(&function))) continue;
    json::Array callees;
    unsigned indirect = 0;
    unsigned ordinal = 0;
    for (const auto &instruction : instructions(function)) {
      const auto *call = dyn_cast<CallBase>(&instruction);
      if (!call) continue;
      if (!call->isInlineAsm()) {
        const auto *callee = dyn_cast<Function>(
            call->getCalledOperand()->stripPointerCastsAndAliases());
        if (!callee) ++indirect;
        else if (!callee->isIntrinsic()) callees.push_back(callee->getName());
        continue;
      }
      const auto *statement = cast<InlineAsm>(call->getCalledOperand());
      assembly.push_back(json::Object{{"function", function.getName()},
          {"ordinal", ordinal++}, {"assembly", statement->getAsmString()},
          {"constraints", statement->getConstraintString()},
          {"side_effects", statement->hasSideEffects()},
          {"callbr", isa<CallBrInst>(instruction)}});
    }
    functions.push_back(json::Object{{"name", function.getName()},
        {"declaration", function.isDeclaration()}, {"callees", std::move(callees)},
        {"indirect_sites", indirect}, {"assembly_sites", ordinal}});
  }
  json::Object result{{"schema", 1}, {"measurement_only", true},
      {"roots", std::move(roots)}, {"functions", std::move(functions)},
      {"type_tags", typeTags}, {"declaration_tags", declarationTags},
      {"type_tag_names", std::move(tagCounts)},
      {"referenced_globals", std::move(globals)},
      {"inline_assembly", std::move(assembly)},
      {"module_assembly", module->getModuleInlineAsm()}};
  std::error_code code;
  raw_fd_ostream out(argv[3], code, sys::fs::OF_Text);
  if (code) { errs() << code.message() << '\n'; return 1; }
  out << formatv("{0:2}\n", json::Value(std::move(result)));
  out.flush();
  if (out.has_error()) { errs() << "cannot write audit output\n"; return 1; }
  return 0;
}
