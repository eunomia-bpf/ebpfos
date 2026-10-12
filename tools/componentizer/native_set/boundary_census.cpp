// SPDX-License-Identifier: GPL-2.0-only
// Scoped native interface diagnostics. No contracts or source are generated.
// BTF sizes describe static types, not dynamic allocation or pointer authority.
#include "../btf_image.h"
#include "llvm/Support/JSON.h"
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

int main(int argc, char **argv) {
  if (argc < 3) {
    errs() << "usage: boundary-census BTF FUNCTION_OR_RECORD...\n";
    return 2;
  }
  ebpfos::BTF image(argv[1]);
  if (!image.data) {
    errs() << image.error << '\n';
    return 1;
  }
  json::Array entries;
  const unsigned kinds[] = {BTF_KIND_FUNC, BTF_KIND_STRUCT, BTF_KIND_UNION};
  for (int argument = 2; argument < argc; ++argument) {
    json::Array matches;
    for (unsigned kind : kinds) {
      for (unsigned id : image.find(kind, argv[argument])) {
        const auto *type = image.type(id);
        json::Object row{{"id", id}, {"kind", kind}};
        if (btf_is_func(type)) {
          const auto *prototype = image.type(type->type);
          row["prototype_id"] = type->type;
          if (prototype && btf_is_func_proto(prototype)) {
            row["return"] = describe(image, prototype->type);
            json::Array parameters;
            for (unsigned i = 0; i < btf_vlen(prototype); ++i) {
              auto parameter = btf_params(prototype)[i];
              auto description = describe(image, parameter.type);
              description["name"] = btf__name_by_offset(image.data, parameter.name_off);
              parameters.push_back(std::move(description));
            }
            row["parameters"] = std::move(parameters);
          }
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
    entries.push_back(json::Object{{"name", argv[argument]},
                                   {"matches", std::move(matches)}});
  }
  outs() << formatv("{0:2}\n", json::Value(std::move(entries)));
}
