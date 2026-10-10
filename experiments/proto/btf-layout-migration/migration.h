#pragma once
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

struct Move { std::string name; size_t from, to, old_size, new_size; bool sign; };
struct Migration {
 std::vector<Move> moves;
 size_t old_size, new_size;
 Migration() {
  btf *types = btf__parse("/layouts.o", nullptr);
  if (libbpf_get_error(types)) throw std::runtime_error("BTF parse failed");
  const int a = btf__find_by_name_kind(types, "old_layout", BTF_KIND_STRUCT);
  const int b = btf__find_by_name_kind(types, "new_layout", BTF_KIND_STRUCT);
  if (a <= 0 || b <= 0) throw std::runtime_error("layout absent");
  const auto *old = btf__type_by_id(types, a), *next = btf__type_by_id(types, b);
  old_size = old->size; new_size = next->size;
  const auto *om = btf_members(old), *nm = btf_members(next);
  for (unsigned int j = 0; j < btf_vlen(next); ++j) {
   const char *name = btf__name_by_offset(types, nm[j].name_off);
   for (unsigned int i = 0; i < btf_vlen(old); ++i) {
    if (std::strcmp(name, btf__name_by_offset(types, om[i].name_off))) continue;
    const auto *ot = btf__type_by_id(types, btf__resolve_type(types, om[i].type));
    const auto *nt = btf__type_by_id(types, btf__resolve_type(types, nm[j].type));
    if (!btf_is_int(ot) || !btf_is_int(nt) || ot->size > 8 || nt->size > 8 ||
        nt->size < ot->size || (om[i].offset % 8) || (nm[j].offset % 8) ||
        !!(btf_int_encoding(ot) & BTF_INT_SIGNED) != !!(btf_int_encoding(nt) & BTF_INT_SIGNED))
     throw std::runtime_error("unsupported retained field");
    moves.push_back({name, om[i].offset/8, nm[j].offset/8, ot->size, nt->size,
                     !!(btf_int_encoding(ot) & BTF_INT_SIGNED)});
   }
  }
  btf__free(types);
 }
 void apply(const void *source, void *dest) const {
  std::memset(dest, 0, new_size);
  for (const auto &m : moves) {
   uint64_t value = 0;
   std::memcpy(&value, static_cast<const char *>(source)+m.from, m.old_size);
   if (m.sign && m.old_size < 8 && (value & (1ULL << (8*m.old_size-1))))
    value |= (~0ULL) << (8*m.old_size);
   std::memcpy(static_cast<char *>(dest)+m.to, &value, m.new_size);
  }
 }
};
