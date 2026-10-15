// SPDX-License-Identifier: GPL-2.0-only
// Relocate exact source write declarations between equal native storage
// layouts. This supplies field permissions, never a call ABI or pointer fact.
#include "../btf_image.h"
#include "../native_set/global_storage_views.h"
#include <fstream>
#include <iostream>
#include <sstream>

namespace {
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
}

int main(int argc, char **argv) {
 if (argc != 6) {
  std::cerr << "usage: field-relocate OLD_BTF NEW_BTF INPUT.tsv OUTPUT.tsv TYPES.csv\n";
  return 2;
 }
 ebpfos::BTF old(argv[1]), next(argv[2]);
 if (!old.data || !next.data) return 3;
 int first = btf__add_btf(old.data, next.data);
 if (first < 1) return 4;
 unsigned delta = first - 1;
 for (auto &[id, tags] : next.storageDeclTags) old.storageDeclTags[id + delta] = tags;
 Relocations relocation(old, next, delta);
 std::ifstream input(argv[3]); std::ostringstream declarations;
 std::string line;
 if (!input || !std::getline(input, line) ||
     line != "function\tbtf_id\toffset\tsize") return 5;
 declarations << line << '\n';
 while (std::getline(input, line)) {
  std::istringstream fields(line); std::string function, extra;
  unsigned id, offset, size;
  if (!(fields >> function >> id >> offset >> size) || fields >> extra ||
      !size || size > 8) return 5;
  unsigned target = relocation.type(id);
  if (!target) {
   std::cerr << "no unique equal native storage layout for " << id << ' ' << old.name(id) << '\n';
   return 6;
  }
  auto bytes = btf__resolve_size(next.data, target);
  if (bytes < 0 || uint64_t(offset) + size > uint64_t(bytes)) return 7;
  declarations << function << '\t' << target << '\t' << offset << '\t' << size << '\n';
 }
 // Validate the whole set before opening either output. A refused suffix
 // must never leave a newly emitted authority prefix for a later load.
 if (!input.eof()) return 8;
 std::ofstream output(argv[4]), mapping(argv[5]);
 if (!output || !mapping) return 8;
 output << declarations.str(); mapping << "old_id,new_id\n";
 for (auto [before, after] : relocation.resolved) mapping << before << ',' << after << '\n';
 return input.eof() && output && mapping ? 0 : 8;
}
