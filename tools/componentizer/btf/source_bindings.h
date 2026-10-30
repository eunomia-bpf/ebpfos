// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/JSON.h"
#include <set>
#include <string>
#include <vector>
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
                    json::Array arrays, json::Array &out) {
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
    arrays.push_back(json::Object{{"elements", std::move(elements)}, {"stride_bits", std::move(strideBits)}});
    path += "[]";
   }
   fields(r->getBaseType(), path, bits, seen, std::move(arrays), out);return;
  }
  unsigned index = 0;
  for (auto *n : r->getElements()) {
   auto *d = dyn_cast<DIDerivedType>(n);
   if (!d || d->getTag() != dwarf::DW_TAG_member) continue;
   std::string name = d->getName().str();if (name.empty()) name = "@" + std::to_string(index);
   fields(d->getBaseType(), path.empty() ? name : path + "." + name,
    bits + d->getOffsetInBits(), seen, json::Array(arrays), out);++index;
  }
 }
public:
 static json::Array slots(DIType *type) {
  json::Array out;fields(type, "", 0, {}, {}, out);return out;
 }
 static std::set<std::string> callbackPaths(const json::Array &slots, uint64_t bits) {
  std::set<std::string> result;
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
    if (!stride || *stride <= 0 || !count || *count < 0) {valid = false;break;}
    uint64_t index = remaining / *stride;remaining %= *stride;
    position = path.find("[]", position);
    if (index >= uint64_t(*count) || position == std::string::npos) {valid = false;break;}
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

} // namespace ebpfos
