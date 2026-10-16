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
 // When duplicate record views are not allocations, their existing native
 // interfaces can identify the view. Require consistent endpoints through
 // unchanged prototypes; never choose by record order or layout alone.
 unsigned interfaceRoot(unsigned id) {
  unsigned result = 0;
  for (unsigned i = 1; i <= delta; ++i) {
   auto *function = old.type(i);
   if (!function || !btf_is_func(function)) continue;
   auto *before = old.type(function->type);
   if (!before || !btf_is_func_proto(before)) continue;
   auto functions = next.find(BTF_KIND_FUNC, old.name(i));
   if (functions.size() != 1 || !sameTags(i, functions[0])) continue;
   auto *after = next.type(next.type(functions[0])->type);
   if (!after || !btf_is_func_proto(after) ||
       !equal(function->type, next.type(functions[0])->type)) continue;
   for (unsigned argument = 0; argument <= btf_vlen(before); ++argument) {
    unsigned a = argument ? btf_params(before)[argument - 1].type : before->type;
    unsigned b = argument ? btf_params(after)[argument - 1].type : after->type;
    for (unsigned depth = 0; a && b && depth < 64; ++depth) {
     if (a == id) {
      if (!equal(id, b) || (result && result != b)) return 0;
      result = b; break;
     }
     auto *x = old.type(a), *y = next.type(b);
     if (!x || !y || btf_kind(x) != btf_kind(y) ||
         !(btf_is_ptr(x) || btf_is_mod(x) || btf_is_typedef(x))) break;
     a = x->type; b = y->type;
    }
   }
  }
  return result;
 }
 // An anonymous callback signature can have several equal native copies:
 // the table field, a named implementation and a generated dispatcher. Bind
 // it through an already identified complete C record and the same member,
 // rather than choosing the first equal signature in native BTF order.
 unsigned memberRoot(unsigned id) {
  unsigned endpoint=id;std::set<unsigned> chain;
  while(endpoint && chain.insert(endpoint).second) {
   auto *part=old.type(endpoint);
   if(!part || !(btf_is_ptr(part) || btf_is_mod(part) || btf_is_typedef(part)))break;
   endpoint=part->type;
  }
  auto *signature=old.type(endpoint);
  if(!signature || !btf_is_func_proto(signature))return 0;
  unsigned result=0;
  for(unsigned owner=1;owner<=delta;++owner) {
   auto *record=old.type(owner);
   if(!record || (!btf_is_struct(record) && !btf_is_union(record)) || old.name(owner).empty())continue;
   for(unsigned field=0;field<btf_vlen(record);++field) {
    unsigned before=btf_members(record)[field].type;std::set<unsigned> seen;
    while(before && before!=id && seen.insert(before).second) {
     auto *part=old.type(before);
     if(!part || !(btf_is_ptr(part) || btf_is_mod(part) || btf_is_typedef(part)))break;
     before=part->type;
    }
    if(before!=id)continue;
    unsigned mapped=type(owner);auto *target=next.type(mapped);
    if(!mapped || !target || btf_kind(record)!=btf_kind(target) || btf_vlen(record)!=btf_vlen(target))continue;
    const auto &a=btf_members(record)[field],&b=btf_members(target)[field];
    if(a.offset!=b.offset || std::string(btf__name_by_offset(old.data,a.name_off))!=
        btf__name_by_offset(next.data,b.name_off))return 0;
    std::set<std::tuple<unsigned,unsigned,bool>> graph;
    if(!layout(a.type,b.type,false,graph))return 0;
    // Ordinary parameter labels may differ. Names carrying verifier argument
    // contracts are part of the callable interface, including nested ones.
    for(auto [left,right,pointee]:graph) {
     auto *x=old.type(left),*y=next.type(right);
     if(!x || !y || !btf_is_func_proto(x))continue;
     for(unsigned i=0;i<btf_vlen(x);++i) {
      llvm::StringRef first=btf__name_by_offset(old.data,btf_params(x)[i].name_off);
      llvm::StringRef second=btf__name_by_offset(next.data,btf_params(y)[i].name_off);
      if((first.contains("__") || second.contains("__")) && first!=second)return 0;
     }
    }
    unsigned left=a.type,right=b.type;
    while(left!=id) {left=old.type(left)->type;right=next.type(right)->type;}
    if(!equal(id,right) || (result && result!=right))return 0;
    result=right;
   }
  }
  return result;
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
  // Native VAR views can retain an ordinary record name (for example a
  // task allocation), not just the generated scalar/array wrapper spelling.
  // Several equal layouts do not identify which allocation owns the fields.
  // Resolve these roots through the existing named VAR before comparing the
  // full storage layout and contracts. Referenced symbols bind separately.
  bool allocationRoot = false;
  if (value || btf_is_struct(source) || btf_is_union(source)) {
   bool allocated = false;
   for (unsigned variable = 1; variable <= delta; ++variable) {
    auto *record = old.type(variable);
    if (!record || !btf_is_var(record) || record->type != id) continue;
    allocationRoot = true;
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
    unsigned targetValue = value ? ebpfos::native_set::globalStorageValue(next.data, target->type) : target->type;
    if (!targetValue || !equal(value ? value : id, targetValue) ||
        source->size != next.type(target->type)->size || !accept(target->type)) return 0;
    allocated = true;
   }
   if ((value || allocationRoot) && !allocated) return 0;
  }
  // A pointer annotation can itself name a storage cell. Nominal pointee
  // equality alone admits every native view of that C record. If the source
  // pointee is a real allocation type, resolve its named VAR and complete
  // storage layout first, then retain that exact endpoint and qualifiers.
  // This is image relocation, not authority to dereference the pointer.
  bool wrapper = btf_is_ptr(source) || btf_is_mod(source) || btf_is_typedef(source);
  unsigned endpoint = wrapper ? source->type : 0;
  std::set<unsigned> chain;
  while (endpoint && chain.insert(endpoint).second) {
   auto *part = old.type(endpoint);
   if (!part || !(btf_is_mod(part) || btf_is_typedef(part))) break;
   endpoint = part->type;
  }
  bool allocatedPointee = false;
  if (wrapper && endpoint) for (unsigned variable = 1; variable <= delta; ++variable) {
   auto *record = old.type(variable);
   if (record && btf_is_var(record) && record->type == endpoint &&
       btf_var(record)->linkage != BTF_VAR_GLOBAL_EXTERN) allocatedPointee = true;
  }
  if (!value && !allocationRoot && allocatedPointee) {
   unsigned target = type(source->type);
   if (!target) return 0;
   for (unsigned candidate : next.find(btf_kind(source), old.name(id))) {
    auto *record = next.type(candidate);
    if (record->type != target || !equal(id, candidate)) continue;
    if (!accept(candidate)) return 0;
   }
   if (result) resolved[id] = result;
   return result;
  }
  if (!value && !allocationRoot) {
   std::vector<unsigned> candidates;
   for (unsigned candidate : next.find(btf_kind(source), old.name(id))) {
    if (equal(id, candidate)) candidates.push_back(candidate);
   }
   if (candidates.size() == 1) result = candidates[0];
   else if (candidates.size() > 1) {
    unsigned endpoint = interfaceRoot(id);
    if (!endpoint) endpoint = memberRoot(id);
    if (std::find(candidates.begin(), candidates.end(), endpoint) != candidates.end()) result = endpoint;
   }
  }
  if (result) resolved[id] = result;
  return result;
 }
};
} // namespace ebpfos::component_link
