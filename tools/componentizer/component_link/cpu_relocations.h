// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "storage_relocations.h"
#include "../idioms/percpu_area_types.h"

namespace ebpfos::component_link {
struct CpuCoordinate {
 unsigned offset, beforeType, afterType;
 std::string symbol;
};
// Coordinates belong to a particular Linux per-CPU allocation. Recover its
// original symbol and relative displacement, then bind that symbol once to
// the target image. Neither a neighboring allocation nor equal byte widths
// can replace the original C storage layout and pointer qualifications.
inline std::optional<CpuCoordinate> cpuCoordinate(Relocations &types,
    const CpuAreaView &before, const CpuAreaView &after,
    uint64_t offset, uint64_t width) {
 auto *root = types.old.type(before.type), *target = types.next.type(after.type);
 if (!width || offset >= before.size || width > before.size - offset) return {};
 auto contracts = [](const BTF &image, unsigned type, unsigned member) {
  std::set<std::tuple<bool,int32_t,std::string>> result;
  auto tags = image.storageDeclTags.find(type);
  if (tags != image.storageDeclTags.end()) for (auto [flag,index,name] : tags->second)
   if (index == -1 || index == int32_t(member)) result.insert({flag,index == -1 ? -1 : 0,name});
  return result;
 };
 if (!types.sameTags(before.variable, after.variable)) return {};
 std::optional<CpuCoordinate> result;
 for (unsigned i = 0; i < btf_vlen(root); ++i) {
  auto member = btf_members(root)[i];
  unsigned bits = btf_member_bit_offset(root, i);
  auto bytes = btf__resolve_size(types.old.data, member.type);
  if (btf_member_bitfield_size(root, i) || bits % 8 || bytes <= 0 ||
      offset < bits / 8 || offset - bits / 8 >= uint64_t(bytes) ||
      width > uint64_t(bytes) - (offset - bits / 8)) continue;
  std::string name = btf__name_by_offset(types.old.data, member.name_off);
  if (name.empty() || result) return {};
  bool found = false;
  for (unsigned j = 0; j < btf_vlen(target); ++j) {
   auto next = btf_members(target)[j];
   if (name != btf__name_by_offset(types.next.data, next.name_off)) continue;
   unsigned nextBits = btf_member_bit_offset(target, j);
   uint64_t relative = offset - bits / 8, coordinate = nextBits / 8 + relative;
   if (found || btf_member_bitfield_size(target, j) || nextBits % 8 ||
       !types.equal(member.type, next.type) ||
       contracts(types.old,before.type,i) != contracts(types.next,after.type,j) || coordinate >= after.size ||
       width > after.size - coordinate) return {};
   result = CpuCoordinate{unsigned(coordinate), member.type, next.type, name};
   found = true;
  }
  if (!found) return {};
 }
 return result;
}
} // namespace ebpfos::component_link
