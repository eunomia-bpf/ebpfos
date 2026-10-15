// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../native_set/global_storage_views.h"
namespace ebpfos::component_link {
struct Relocations {
 ebpfos::BTF &old, &next;
 unsigned delta;
 std::map<unsigned,unsigned> resolved;
 Relocations(ebpfos::BTF &before, ebpfos::BTF &after, unsigned shift)
     : old(before), next(after), delta(shift) {}

 bool layout(unsigned before, unsigned after, bool pointee,
             std::set<std::tuple<unsigned,unsigned,bool>> &visited) {
  unsigned target = delta + after;
  if (!before || !after) return !before && !after;
  auto *a = old.type(before), *b = next.type(after);
  if (!a || !b || btf_kind(a) != btf_kind(b) || old.name(before) != next.name(after) ||
      btf_kflag(a) != btf_kflag(b) || !sameTags(before, after)) return false;
  if (!visited.insert({before, after, pointee}).second) return true;
  // Pointer targets retain nominal C identity and all qualifiers/contracts.
  // A write to the pointer cell grants no permission to write its pointee.
  // Stop at a named object, as the source object-layout classifier does;
  // unrelated reachable objects need not share this layout version.
  if (pointee && !old.name(before).empty() &&
      (btf_is_struct(a) || btf_is_union(a) || btf_is_fwd(a))) return true;
  if (btf_vlen(a) != btf_vlen(b)) return false;
  if (btf_is_struct(a) || btf_is_union(a)) {
   if (a->size != b->size) return false;
   for (unsigned i = 0; i < btf_vlen(a); ++i) {
    auto x = btf_members(a)[i], y = btf_members(b)[i];
    if (x.offset != y.offset || std::string(btf__name_by_offset(old.data, x.name_off)) !=
        btf__name_by_offset(next.data, y.name_off) || !layout(x.type, y.type, false, visited)) return false;
   }
   return true;
  }
  if (btf_is_array(a)) {
   auto *x = btf_array(a), *y = btf_array(b);
   return x->nelems == y->nelems && layout(x->index_type, y->index_type, false, visited) &&
       layout(x->type, y->type, false, visited);
  }
  if (btf_is_ptr(a)) return layout(a->type, b->type, true, visited);
  if (btf_is_typedef(a) || btf_is_const(a) || btf_is_volatile(a) ||
      btf_is_restrict(a) || btf_is_type_tag(a)) return layout(a->type, b->type, pointee, visited);
  if (btf_is_func_proto(a)) {
   if (!layout(a->type, b->type, false, visited)) return false;
   for (unsigned i = 0; i < btf_vlen(a); ++i)
    if (!layout(btf_params(a)[i].type, btf_params(b)[i].type, false, visited)) return false;
   return true;
  }
  std::set<std::pair<unsigned,unsigned>> exact;
  return old.sameGraph(before, target, exact);
 }
 bool equal(unsigned before, unsigned after) {
  std::set<std::tuple<unsigned,unsigned,bool>> visited;
  return layout(before, after, false, visited);
 }
 bool sameTags(unsigned before, unsigned after) const {
  auto a = old.storageDeclTags.find(before), b = next.storageDeclTags.find(after);
  return a == old.storageDeclTags.end() ? b == next.storageDeclTags.end()
      : b != next.storageDeclTags.end() && a->second == b->second;
 }
 unsigned type(unsigned id) {
  if (auto known = resolved.find(id); known != resolved.end()) return known->second;
  auto *source = old.type(id);
  if (!id || !source) return 0;
  unsigned result = 0;
  auto accept = [&](unsigned candidate) {
   if (result && result != candidate) return false;
   result = candidate; return true;
  };
  // A generated wrapper name embeds its old C type ID. Its allocation's
  // real VAR name and complete C storage layout supply identity across images.
  // Ignore no source field, qualifier or declaration tag at that boundary.
  unsigned value = ebpfos::native_set::globalStorageValue(old.data, id);
  if (value) {
   bool allocated = false;
   for (unsigned variable = 1; variable <= delta; ++variable) {
    auto *record = old.type(variable);
    if (!record || !btf_is_var(record) || record->type != id) continue;
    auto name = old.name(variable);
    if (name.empty() || btf_var(record)->linkage == BTF_VAR_GLOBAL_EXTERN ||
        old.find(BTF_KIND_VAR, name).size() != 1) return 0;
    auto variables = next.find(BTF_KIND_VAR, name);
    // Scalar/array wrappers can be shared by many unrelated allocations.
    // A removed sibling does not change the wrapper's C storage layout.
    // Actual referenced symbols are bound separately by the global pass.
    if (variables.empty()) continue;
    if (variables.size() != 1) return 0;
    auto *target = next.type(variables[0]);
    if (btf_var(record)->linkage != btf_var(target)->linkage ||
        !sameTags(variable, variables[0]) || !sameTags(id, target->type)) return 0;
    unsigned targetValue = ebpfos::native_set::globalStorageValue(next.data, target->type);
    if (!targetValue || !equal(value, targetValue) ||
        source->size != next.type(target->type)->size || !accept(target->type)) return 0;
    allocated = true;
   }
   if (!allocated) return 0;
  } else {
   for (unsigned candidate : next.find(btf_kind(source), old.name(id))) {
    if (equal(id, candidate) && !accept(candidate)) return 0;
   }
  }
  if (result) resolved[id] = result;
  return result;
 }
};
} // namespace ebpfos::component_link
