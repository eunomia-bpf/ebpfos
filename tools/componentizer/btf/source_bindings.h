// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/IR/Module.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/Path.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/JSON.h"
#ifdef EBPFOS_BTF_BINDINGS
#include <bpf/btf.h>
#endif
#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>
#include <tuple>
namespace ebpfos {
using namespace llvm;
// Source debug types complete shapes which the image BTF did not retain.
// This is discovery only: neither type reader grants an execution contract.
class SourceBindings {
 static DIType *resolve(DIType *type) {
  std::set<DIType *> seen;
  while (type && seen.insert(type).second) {
   auto *d = dyn_cast<DIDerivedType>(type);
   if (!d || (d->getTag() != dwarf::DW_TAG_typedef && d->getTag() != dwarf::DW_TAG_const_type &&
       d->getTag() != dwarf::DW_TAG_volatile_type && d->getTag() != dwarf::DW_TAG_restrict_type &&
       d->getTag() != dwarf::DW_TAG_atomic_type)) break;
   type = d->getBaseType();
  }
  return type;
 }
 static DISubroutineType *callback(DIType *type) {
  auto *d = dyn_cast_or_null<DIDerivedType>(resolve(type));
  return d && d->getTag() == dwarf::DW_TAG_pointer_type ?
   dyn_cast_or_null<DISubroutineType>(resolve(d->getBaseType())) : nullptr;
 }
 static bool table(DIType *type, std::set<DIType *> seen = {}) {
  type = resolve(type);
  if (!type || !seen.insert(type).second) return false;
  auto *r = dyn_cast<DICompositeType>(type);
  if (!r) return false;
  if (r->getTag() == dwarf::DW_TAG_array_type) return callback(r->getBaseType()) || table(r->getBaseType(), seen);
  for (auto *n : r->getElements()) if (auto *d = dyn_cast<DIDerivedType>(n))
   if (d->getTag() == dwarf::DW_TAG_member && (callback(d->getBaseType()) || table(d->getBaseType(), seen))) return true;
  return false;
 }
 static void fields(DIType *type, std::string path, uint64_t bits, std::set<DIType *> seen,
                    json::Array arrays, json::Array &out, bool storageTail = true) {
  type = resolve(type);
  if (!type || !seen.insert(type).second) return;
  auto *p = dyn_cast<DIDerivedType>(type);
  DIType *target = p && p->getTag() == dwarf::DW_TAG_pointer_type ? resolve(p->getBaseType()) : nullptr;
  if (callback(type) || (target && table(target))) {
   out.push_back(json::Object{{"kind", callback(type) ? "callback" : "operations_pointer"},
    {"path", path}, {"bit_offset", bits}, {"arrays", std::move(arrays)}});return;
  }
  auto *r = dyn_cast<DICompositeType>(type);
  if (!r) return;
  if (r->getTag() == dwarf::DW_TAG_array_type) {
   std::vector<ConstantInt *> counts;
   for (auto *n : r->getElements()) {
    auto *bound = dyn_cast<DISubrange>(n);
    counts.push_back(bound ? bound->getCount().dyn_cast<ConstantInt *>() : nullptr);
   }
   for (unsigned index = 0; index < counts.size(); ++index) {
    auto *count = counts[index];
    auto *element = resolve(r->getBaseType());
    uint64_t stride = element ? element->getSizeInBits() : 0;
    for (unsigned later = index + 1; later < counts.size(); ++later) {
     auto *following = counts[later];
     if (!following || following->isNegative() ||
         (following->getZExtValue() && stride > UINT64_MAX / following->getZExtValue())) {
      stride = 0;break;
     }
     stride *= following->getZExtValue();
    }
    json::Value elements = count && !count->isNegative() ?
     json::Value(count->getZExtValue()) : json::Value(nullptr);
    json::Value strideBits = stride ? json::Value(stride) : json::Value(nullptr);
    json::Object dimension{{"elements", std::move(elements)}, {"stride_bits", std::move(strideBits)}};
    if(!count || count->isNegative() || count->isZero())dimension["storage_tail"]=storageTail;
    arrays.push_back(std::move(dimension));
    path += "[]";
   }
   // Array elements have their own fixed stride, not an allocation tail.
   fields(r->getBaseType(), path, bits, seen, std::move(arrays), out, false);return;
  }
  DIDerivedType *last=nullptr;
  for(auto *n:r->getElements())if(auto *d=dyn_cast<DIDerivedType>(n))
   if(d->getTag()==dwarf::DW_TAG_member)last=d;
  unsigned index = 0;
  for (auto *n : r->getElements()) {
   auto *d = dyn_cast<DIDerivedType>(n);
   if (!d || d->getTag() != dwarf::DW_TAG_member) continue;
   std::string name = d->getName().str();if (name.empty()) name = "@" + std::to_string(index);
   fields(d->getBaseType(), path.empty() ? name : path + "." + name,
    bits + d->getOffsetInBits(), seen, json::Array(arrays), out,
    storageTail && (r->getTag()==dwarf::DW_TAG_union_type || d==last));++index;
  }
 }
public:
 struct FunctionMembers {
  std::set<const DISubprogram *> inlined;
  uint64_t withoutLocation = 0, withoutScope = 0;
 };
 // Keep actual inline scopes once for binding discovery and emitted-body
 // provenance. These are observations, never a complete-copy assertion.
 static FunctionMembers functionMembers(const Function &function) {
  FunctionMembers result;
  for (const Instruction &instruction : instructions(function)) {
   if (isa<DbgInfoIntrinsic>(instruction)) continue;
   auto *location = instruction.getDebugLoc().get();
   if (!location) ++result.withoutLocation;
   for (; location; location = location->getInlinedAt()) {
    auto *member = location->getScope()->getSubprogram();
    if (!member) ++result.withoutScope;
    if (location->getInlinedAt() && member && member != function.getSubprogram())
     result.inlined.insert(member);
   }
  }
  return result;
 }
 static json::Value sourceOrigin(const MDNode *record) {
  if(!record || record->getNumOperands()!=7)return nullptr;
  SmallVector<StringRef,7> fields;
  for(const MDOperand &operand:record->operands()) {
   auto *text=dyn_cast_or_null<MDString>(operand);if(!text)return nullptr;
   fields.push_back(text->getString());
  }
  uint64_t line=0;if(fields[2].getAsInteger(10,line))return nullptr;
  auto path=[](StringRef directory,StringRef filename) {
   if(filename.empty())return std::string();
   SmallString<256> result;
   if(!sys::path::is_absolute(filename))result=directory;
   sys::path::append(result,filename);sys::path::remove_dots(result,true);
   return result.str().str();
  };
  return json::Object{{"file",path(fields[0],fields[1])},{"line",line},
   {"name",fields[3].str()},{"linkage_name",fields[4].str()},
   {"unit",path(fields[5],fields[6])}};
 }
 static json::Value sourceOrigin(const DISubprogram *scope) {
  return sourceOrigin(sourceScopeRecord(scope));
 }
 static json::Object emittedOrigins(const Function &function) {
  auto members=functionMembers(function);json::Array inlined;
  using Key=std::tuple<std::string,uint64_t,std::string,std::string,std::string>;
  std::map<Key,json::Value> observed;
  for (auto *scope:members.inlined) {
   auto origin=sourceOrigin(scope);auto *row=origin.getAsObject();
   if (!row) {++members.withoutScope;continue;}
   Key key{row->getString("file")->str(),uint64_t(*row->getInteger("line")),
    row->getString("name")->str(),row->getString("linkage_name")->str(),
    row->getString("unit")->str()};
   observed.emplace(std::move(key),std::move(origin));
  }
  for (auto &[key,origin]:observed) inlined.push_back(std::move(origin));
  json::Value definition=sourceOrigin(function.getSubprogram());json::Array owners;
  auto *scope=function.getSubprogram();bool artificial=scope&&scope->isArtificial();
  if(auto *records=function.getMetadata(SourceScopes)) {
   for(const MDOperand &operand:records->operands()) {
    auto origin=sourceOrigin(dyn_cast_or_null<MDNode>(operand));
    if(!origin.getAsObject())continue;
    if(!artificial&&records->getNumOperands()==1)definition=std::move(origin);
    else owners.push_back(std::move(origin));
   }
  }
  json::Value outlinedGaps=nullptr;
  if(auto gaps=sourceOwnershipGaps(function))
   outlinedGaps=json::Object{{"instructions_without_location",gaps->withoutLocation},
    {"locations_without_source_scope",gaps->withoutScope},
    {"unavailable",gaps->unavailable}};
  return json::Object{{"definition",std::move(definition)},
   {"compiler_generated",artificial},{"source_owners",std::move(owners)},
   {"outlined_source_gaps",std::move(outlinedGaps)},
   {"inlined",std::move(inlined)},
   {"instructions_without_location",members.withoutLocation},
   {"locations_without_source_scope",members.withoutScope}};
 }
 // Image BTF and configured source readers complete one entry inventory.
 // This joins discovery records; it grants no context or ownership.
 static json::Array mergeEntries(json::Array native,std::map<std::string,json::Array> source) {
  std::map<std::string,json::Array> ids;
  for(auto &v:native) {
   auto &row=*v.getAsObject();ids[row.getString("name")->str()]=std::move(*row.getArray("btf_ids"));
  }
  std::set<std::string> names;
  for(auto &p:ids)names.insert(p.first);
  for(auto &p:source)names.insert(p.first);
  json::Array out;
  for(auto &name:names)out.push_back(json::Object{{"name",name},
   {"btf_ids",std::move(ids[name])},{"source",std::move(source[name])}});
  return out;
 }
 static json::Array slots(DIType *type) {
  json::Array out;fields(type, "", 0, {}, {}, out);return out;
 }
 static std::set<std::string> callbackPaths(const json::Array &slots, uint64_t bits,
                                          std::optional<uint64_t> storageBits = {}) {
  std::set<std::string> result;
  if(storageBits && bits>=*storageBits)return result;
  for (auto &value : slots) {
   auto *slot = value.getAsObject();
   if (slot->getString("kind") != "callback") continue;
   auto base = slot->getInteger("bit_offset");
   if (!base || *base < 0 || uint64_t(*base) > bits) continue;
   uint64_t remaining = bits - *base;std::string path = slot->getString("path")->str();
   bool valid = true;size_t position = 0;
   for (auto &item : *slot->getArray("arrays")) {
    auto *array = item.getAsObject();
    auto stride = array->getInteger("stride_bits"), count = array->getInteger("elements");
    // Flexible and GNU zero-length declarations need a concrete allocation.
    // Only its tail can supply cells; fixed dimensions keep their bounds.
    bool incomplete = !count || !*count;
    if (!stride || *stride <= 0 || (!incomplete && *count < 0) ||
        (incomplete && (!storageBits || !array->getBoolean("storage_tail").value_or(false)))) {valid = false;break;}
    uint64_t index = remaining / *stride;remaining %= *stride;
    position = path.find("[]", position);
    if ((!incomplete && index >= uint64_t(*count)) || position == std::string::npos) {valid = false;break;}
    std::string replacement = "[" + std::to_string(index) + "]";
    path.replace(position, 2, replacement);position += replacement.size();
   }
   if (valid && !remaining) result.insert(std::move(path));
  }
  return result;
 }

 static json::Array records(Module &module) {
  DebugInfoFinder debug;debug.processModule(module);
  json::Array out;
  for (auto *type : debug.types()) {
   auto *r = dyn_cast<DICompositeType>(type);
   if (!r || r->isForwardDecl() || r->getTag() == dwarf::DW_TAG_array_type) continue;
   json::Array slots;fields(r, "", 0, {}, {}, slots);
   if (!slots.empty()) out.push_back(json::Object{{"name", r->getName().str()},
    {"module", module.getModuleIdentifier()}, {"source", module.getSourceFileName()},
    {"slots", std::move(slots)}});
  }
  return out;
 }
 static json::Array storage(Module &module) {
  json::Array out;
  for (auto &global : module.globals()) {
   SmallVector<DIGlobalVariableExpression *, 1> debug;
   global.getDebugInfo(debug);
   for (auto *expression : debug) {
    auto *variable = expression->getVariable();
    json::Array slots;fields(variable->getType(), "", 0, {}, {}, slots);
    if (!slots.empty()) out.push_back(json::Object{{"name", global.getName().str()},
     {"module", module.getModuleIdentifier()}, {"source", module.getSourceFileName()},
     {"slots", std::move(slots)}});
   }
  }
  return out;
 }
};

// Image and source shapes have separate representations but one shared
// reader for each. Consumers do not rediscover BTF callback fields.
#ifdef EBPFOS_BTF_BINDINGS
class BTFBindings {
 btf *types;
 std::map<unsigned, bool> tableCache;
 unsigned resolve(unsigned id) const {
  std::set<unsigned> seen;
  while (id && seen.insert(id).second) {
   auto *t = btf__type_by_id(types, id);
   if (!t) return 0;
   if (!(btf_is_mod(t) || btf_is_typedef(t) || btf_is_type_tag(t))) return id;
   id = t->type;
  }
  return 0;
 }
 unsigned callback(unsigned id) const {
  auto *t = btf__type_by_id(types, resolve(id));
  if (!t || !btf_is_ptr(t)) return 0;
  unsigned proto = resolve(t->type);
  auto *p = btf__type_by_id(types, proto);
  return p && btf_is_func_proto(p) ? proto : 0;
 }
 bool table(unsigned id, std::set<unsigned> seen = {}) {
  id = resolve(id);
  if (!id || !seen.insert(id).second) return false;
  if (auto found = tableCache.find(id); found != tableCache.end()) return found->second;
  auto *t = btf__type_by_id(types, id);
  if (btf_is_array(t)) return callback(btf_array(t)->type) || table(btf_array(t)->type, seen);
  if (!(btf_is_struct(t) || btf_is_union(t))) return false;
  for (unsigned i = 0; i < btf_vlen(t); ++i) {
   unsigned member = btf_members(t)[i].type;
   // Follow embedded records/arrays, never arbitrary object-pointer graphs.
   if (callback(member) || table(member, seen)) return tableCache[id] = true;
  }
  return tableCache[id] = false;
 }
 void fields(unsigned root, unsigned id, std::string path, uint64_t bits,
             json::Array dimensions, std::set<unsigned> seen, json::Array &out) {
  id = resolve(id);
  if (!id || !seen.insert(id).second) return;
  auto *t = btf__type_by_id(types, id);
  if (btf_is_array(t)) {
   auto *a = btf_array(t);
   dimensions.push_back(json::Object{{"elements", a->nelems},
    {"stride_bits", int64_t(btf__resolve_size(types, a->type)) * 8}});
   fields(root, a->type, path + "[]", bits, std::move(dimensions), seen, out);
   return;
  }
  unsigned proto = callback(id), target = btf_is_ptr(t) ? resolve(t->type) : 0;
  if (proto || (target && table(target))) {
   out.push_back(json::Object{{"kind", proto ? "callback" : "operations_pointer"},
    {"record_btf_id", root}, {"path", path}, {"bit_offset", bits},
    {"type_btf_id", id}, {"prototype_btf_id", proto}, {"target_btf_id", target},
    {"arrays", std::move(dimensions)}});
   return;
  }
  if (!(btf_is_struct(t) || btf_is_union(t))) return;
  for (unsigned i = 0; i < btf_vlen(t); ++i) {
   auto &m = btf_members(t)[i];
   std::string name = btf__name_by_offset(types, m.name_off);
   if (name.empty()) name = "@" + std::to_string(i);
   fields(root, m.type, path.empty() ? name : path + "." + name,
    bits + btf_member_bit_offset(t, i), json::Array(dimensions), seen, out);
  }
 }
public:
 explicit BTFBindings(btf *b) : types(b) {}
 // The BTF entry inventory is shared by every consumer. No name or
 // callback-record convention selects an entry or grants it a context.
 json::Array entries() const {
  std::map<std::string,json::Array> ids;
  for (unsigned id = 1; id < btf__type_cnt(types); ++id) {
   auto *t = btf__type_by_id(types, id);
   if (btf_is_func(t)) ids[btf__name_by_offset(types, t->name_off)].push_back(id);
  }
  json::Array out;
  for (auto &[name, matches] : ids)
   out.push_back(json::Object{{"name",name},{"btf_ids",std::move(matches)}});
  return out;
 }
 json::Array records() {
  json::Array out;
  for (unsigned id = 1; id < btf__type_cnt(types); ++id) {
   auto *t = btf__type_by_id(types, id);
   if (!(btf_is_struct(t) || btf_is_union(t))) continue;
   json::Array slots;
   fields(id, id, "", 0, {}, {}, slots);
   if (!slots.empty()) out.push_back(json::Object{{"btf_id", id},
    {"name", btf__name_by_offset(types, t->name_off)}, {"slots", std::move(slots)}});
  }
  return out;
 }
 json::Array storage() {
  json::Array out;
  for (unsigned id = 1; id < btf__type_cnt(types); ++id) {
   auto *t = btf__type_by_id(types, id);
   if (!btf_is_var(t)) continue;
   json::Array slots;
   fields(resolve(t->type), t->type, "", 0, {}, {}, slots);
   if (!slots.empty()) out.push_back(json::Object{{"btf_id", id},
    {"name", btf__name_by_offset(types, t->name_off)}, {"type_btf_id", t->type},
    {"slots", std::move(slots)}});
  }
  return out;
 }
};

#endif // EBPFOS_BTF_BINDINGS

} // namespace ebpfos
