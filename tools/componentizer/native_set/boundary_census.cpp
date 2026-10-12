// SPDX-License-Identifier: GPL-2.0-only
// Scoped native interface diagnostics. No contracts or source are generated.
// BTF sizes describe static types, not dynamic allocation or pointer authority.
#include "../btf_image.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Format.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

static json::Object describe(const ebpfos::BTF &image, unsigned id) {
  json::Array chain;
  std::set<unsigned> seen;
  unsigned leaf = id;
  while (leaf && seen.insert(leaf).second) {
    const auto *type = image.type(leaf);
    if (!type) break;
    unsigned kind = btf_kind(type);
    chain.push_back(json::Object{{"id", leaf}, {"kind", kind},
                                 {"name", image.name(leaf)}});
    if (!btf_is_ptr(type) && !btf_is_mod(type) && !btf_is_typedef(type) &&
        !btf_is_type_tag(type)) break;
    leaf = type->type;
  }
  json::Object result{{"id", id}, {"chain", std::move(chain)}};
  const auto *type = image.type(leaf);
  if (!type || !leaf) return result;
  result["leaf_kind"] = btf_kind(type);
  if (btf_is_int(type) || btf_is_struct(type) || btf_is_union(type) ||
      btf_is_enum(type) || btf_is_enum64(type))
    result["static_size_bytes"] = type->size;
  if (btf_is_int(type)) {
    result["integer_bits"] = btf_int_bits(type);
    result["integer_encoding"] = btf_int_encoding(type);
  }
  if (btf_is_array(type)) {
    result["array_elements"] = btf_array(type)->nelems;
    result["array_element_type"] = btf_array(type)->type;
  }
  return result;
}

static void prototype(const ebpfos::BTF &image, unsigned id, json::Object &row) {
  const auto *type = image.type(id);
  if (!type || !btf_is_func_proto(type)) return;
  row["prototype_id"] = id;
  row["return"] = describe(image, type->type);
  json::Array parameters;
  for (unsigned i = 0; i < btf_vlen(type); ++i) {
    auto parameter = btf_params(type)[i];
    auto description = describe(image, parameter.type);
    description["name"] = btf__name_by_offset(image.data, parameter.name_off);
    parameters.push_back(std::move(description));
  }
  row["parameters"] = std::move(parameters);
}

int main(int argc, char **argv) {
  if (argc < 3) {
    errs() << "usage: boundary-census BTF [--elf ELF] FUNCTION_OR_RECORD...\n";
    return 2;
  }
  ebpfos::BTF image(argv[1]);
  if (!image.data) {
    errs() << image.error << '\n';
    return 1;
  }
  int first = 2;
  std::map<std::string, std::vector<json::Object>> symbols;
  unsigned symbolErrors = 0;
  bool inspectSymbols = StringRef(argv[2]) == "--elf";
  if (inspectSymbols) {
    if (argc < 5) {
      errs() << "--elf requires an ELF file and at least one name\n";
      return 2;
    }
    first = 4;
    std::set<std::string> requested;
    for (int i = first; i < argc; ++i) requested.insert(argv[i]);
    auto binary = object::ObjectFile::createObjectFile(argv[3]);
    if (!binary) {
      errs() << toString(binary.takeError()) << '\n';
      return 1;
    }
    const auto &file = *binary->getBinary();
    if (!isa<object::ELFObjectFileBase>(&file)) {
      errs() << "native symbol inspection requires ELF\n";
      return 1;
    }
    for (const auto &symbol : file.symbols()) {
      auto name = symbol.getName();
      if (!name) {
        consumeError(name.takeError());
        ++symbolErrors;
        continue;
      }
      if (!requested.count(name->str())) continue;
      auto address = symbol.getAddress();
      auto section = symbol.getSection();
      if (!address || !section) {
        if (!address) consumeError(address.takeError());
        if (!section) consumeError(section.takeError());
        ++symbolErrors;
        continue;
      }
      object::ELFSymbolRef native(symbol);
      uint64_t size = native.getSize();
      bool text = *section != file.section_end() && (*section)->isText();
      bool extent = text && size && *address >= (*section)->getAddress() &&
          *address - (*section)->getAddress() <= (*section)->getSize() &&
          size <= (*section)->getSize() - (*address - (*section)->getAddress());
      // Preserve aliases and zero-size symbols as observations. Neither their
      // presence nor a matching BTF name establishes the original call ABI.
      symbols[name->str()].push_back(json::Object{
          {"address", formatv("{0:x}", *address).str()}, {"size_bytes", size},
          {"elf_type", native.getELFType()}, {"binding", native.getBinding()},
          {"executable_extent", extent}});
    }
  }
  json::Array entries;
  const unsigned kinds[] = {BTF_KIND_FUNC, BTF_KIND_STRUCT, BTF_KIND_UNION,
                            BTF_KIND_VAR};
  for (int argument = first; argument < argc; ++argument) {
    json::Array matches;
    for (unsigned kind : kinds) {
      for (unsigned id : image.find(kind, argv[argument])) {
        const auto *type = image.type(id);
        json::Object row{{"id", id}, {"kind", kind}};
        if (btf_is_func(type)) {
          row["prototype_id"] = type->type;
          prototype(image, type->type, row);
          json::Array tags;
          for (auto target : {id, type->type}) {
            auto found = image.storageDeclTags.find(target);
            if (found == image.storageDeclTags.end()) continue;
            for (const auto &[kflag, component, name] : found->second)
              tags.push_back(json::Object{{"target", target == id ? "function" : "prototype"},
                  {"component", component}, {"name", name}, {"kflag", kflag}});
          }
          row["declaration_tags"] = std::move(tags);
        } else if (btf_is_var(type)) {
          // A declaration variable retains its source function-pointer type.
          // It is not a FUNC, native body, registration or ABI/context proof.
          row["declared_type"] = describe(image, type->type);
          const auto *pointer = image.type(image.strip(type->type));
          if (pointer && btf_is_ptr(pointer))
            prototype(image, image.strip(pointer->type), row);
        } else {
          row["static_size_bytes"] = type->size;
          json::Array members;
          for (unsigned i = 0; i < btf_vlen(type); ++i) {
            auto member = btf_members(type)[i];
            auto description = describe(image, member.type);
            description["name"] = btf__name_by_offset(image.data, member.name_off);
            description["bit_offset"] = btf_member_bit_offset(type, i);
            description["bitfield_bits"] = btf_member_bitfield_size(type, i);
            members.push_back(std::move(description));
          }
          row["members"] = std::move(members);
        }
        matches.push_back(std::move(row));
      }
    }
    json::Object entry{{"name", argv[argument]}, {"matches", std::move(matches)}};
    if (inspectSymbols) {
      json::Array found;
      for (auto symbol : symbols[argv[argument]]) found.push_back(std::move(symbol));
      entry["elf_symbols"] = std::move(found);
      entry["elf_symbol_read_errors"] = symbolErrors;
    }
    entries.push_back(std::move(entry));
  }
  outs() << formatv("{0:2}\n", json::Value(std::move(entries)));
}
