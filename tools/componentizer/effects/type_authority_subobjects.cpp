// SPDX-License-Identifier: GPL-2.0-only
// Project the same source-written type authority through BTF value subobjects.
// No pointer is followed, and no enclosing type receives blanket authority.
#include "type_authority_tables.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <memory>

using Authority = ebpfos::effects::TypeWriteAuthority;

static unsigned unqualified(const btf *types, unsigned id) {
  std::set<unsigned> seen;
  while (id && seen.insert(id).second) {
    const auto *type = btf__type_by_id(types, id);
    if (!type) return 0;
    if (!btf_is_mod(type) && !btf_is_typedef(type)) return id;
    id = type->type;
  }
  return 0;
}

static void contained(const btf *types, unsigned root, unsigned id,
                      unsigned base, unsigned offset, unsigned width,
                      std::set<unsigned> path, Authority::Subobjects &parts) {
  id = unqualified(types, id);
  const auto *type = btf__type_by_id(types, id);
  if (!id || !type || !path.insert(id).second) return;
  const auto size = btf__resolve_size(types, id);
  if (size <= 0 || uint64_t(size) > UINT32_MAX || offset < base ||
      width > uint64_t(size) || offset - base > uint64_t(size) - width)
    return;
  // Unions provide no selected-member fact. Do not project through one.
  if (btf_is_union(type)) return;
  if (id != root) parts[root].push_back({id, base, unsigned(size)});
  if (btf_is_struct(type)) {
    for (unsigned i = 0; i < btf_vlen(type); ++i) {
      auto bit = btf_member_bit_offset(type, i);
      if (btf_member_bitfield_size(type, i) || bit % 8) continue;
      auto member = btf_members(type)[i];
      const auto bytes = btf__resolve_size(types, member.type);
      auto relative = bit / 8;
      if (bytes <= 0 || relative > uint64_t(size) ||
          uint64_t(bytes) > uint64_t(size) - relative ||
          base > UINT32_MAX - relative)
        continue;
      contained(types, root, member.type, base + relative, offset, width,
                path, parts);
    }
  } else if (btf_is_array(type)) {
    const auto *array = btf_array(type);
    const auto bytes = btf__resolve_size(types, array->type);
    if (bytes <= 0) return;
    // Visit only the element containing this measured request. Crossing an
    // element boundary supplies no authority from that element's type.
    uint64_t element = (offset - base) / uint64_t(bytes);
    uint64_t displacement = element * uint64_t(bytes);
    if (element >= array->nelems || displacement > UINT32_MAX - base) return;
    contained(types, root, array->type, base + unsigned(displacement),
              offset, width, path, parts);
  }
}

int main(int argc, char **argv) {
  if (argc != 7) {
    std::cerr << "usage: type-authority-subobjects IMAGE_BTF TYPES.tsv ORIGINAL.tsv "
                 "REQUESTS.tsv OUTPUT.tsv TIERS.csv\n";
    return 2;
  }
  try {
    std::unique_ptr<btf, decltype(&btf__free)> types(btf__parse(argv[1], nullptr),
                                                  btf__free);
    if (libbpf_get_error(types.get())) {
      types.release();
      throw std::runtime_error("cannot read image BTF");
    }
    if (!types) throw std::runtime_error("cannot read image BTF");
    auto requests = ebpfos::effects::authority_tables::read(argv[4]);
    Authority::Subobjects parts;
    for (const auto &[function, type, offset, width] : requests) {
      (void)function;
      contained(types.get(), type, type, 0, offset, width, {}, parts);
    }
    // The original CLI's five table arguments follow the image argument.
    return ebpfos::effects::authority_tables::materialize(argv + 1,
                                                          std::move(parts));
  } catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
