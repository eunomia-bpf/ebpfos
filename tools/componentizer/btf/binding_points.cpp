// SPDX-License-Identifier: GPL-2.0-only
// Discover binding shapes, without an interface-name list or an admission gate.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Instructions.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace llvm;
static cl::opt<std::string> Input("btf", cl::Required), Output("out", cl::Required);
static cl::list<std::string> Sources("source", cl::ZeroOrMore,
 cl::desc("Configured source LLVM modules; repeat for the whole image"));

class Bindings {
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
 explicit Bindings(btf *b) : types(b) {}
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

// Source debug types complete shapes which the image BTF did not retain.
// This is discovery only: neither type reader grants an execution contract.
class SourceBindings {
 static DIType *resolve(DIType *type) {
  std::set<DIType *> seen;
  while (type && seen.insert(type).second) {
   auto *d = dyn_cast<DIDerivedType>(type);
   if (!d || (d->getTag() != dwarf::DW_TAG_typedef && d->getTag() != dwarf::DW_TAG_const_type &&
       d->getTag() != dwarf::DW_TAG_volatile_type && d->getTag() != dwarf::DW_TAG_restrict_type)) break;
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

int main(int argc, char **argv) {
 cl::ParseCommandLineOptions(argc, argv);
 btf *types = btf__parse(Input.c_str(), nullptr);
 if (libbpf_get_error(types)) { errs() << "binding-points: cannot read BTF\n"; return 1; }
 struct Guard { btf *b; ~Guard() { btf__free(b); } } guard{types};
 std::map<std::string, json::Array> ids;
 for (unsigned id = 1; id < btf__type_cnt(types); ++id) {
  auto *t = btf__type_by_id(types, id);
  if (btf_is_func(t)) ids[btf__name_by_offset(types, t->name_off)].push_back(id);
 }
 std::map<std::string, json::Array> source;
 LLVMContext context;
 json::Array sourceRecords, sourceStorage;
 for (auto &path : Sources) {
  SMDiagnostic diagnostic;
  auto module = parseIRFile(path, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 1; }
  for (auto &record : SourceBindings::records(*module)) sourceRecords.push_back(std::move(record));
  for (auto &record : SourceBindings::storage(*module)) sourceStorage.push_back(std::move(record));
  for (auto &f : *module) if (!f.isDeclaration() && !f.isIntrinsic()) {
   source[f.getName().str()].push_back(json::Object{{"module", path},
    {"source", module->getSourceFileName()}, {"section", f.getSection().str()},
    {"line", f.getSubprogram() ? f.getSubprogram()->getLine() : 0}});
   // Optimization can remove an inline definition completely. Its scopes
   // still name every surviving holder, including transitive inline copies.
   // Keep these as private members, never manufacture a patchable entry.
   std::set<const DISubprogram *> members;
   for (auto &block : f) for (auto &instruction : block)
    for (auto *location = instruction.getDebugLoc().get(); location;
         location = location->getInlinedAt()) {
     auto *member = location->getScope()->getSubprogram();
     if (location->getInlinedAt() && member && member != f.getSubprogram())
      members.insert(member);
    }
   for (auto *member : members) {
    StringRef name = member->getLinkageName();
    if (name.empty()) name = member->getName();
    source[name.str()].push_back(json::Object{{"module", path},
     {"source", member->getFile() ? member->getFile()->getFilename().str() : module->getSourceFileName()},
     {"line", member->getLine()}, {"private_in", f.getName().str()}});
   }
  }
 }
 std::set<std::string> names;
 for (auto &p : ids) names.insert(p.first);
 for (auto &p : source) names.insert(p.first);
 json::Array entries;
 for (auto &name : names) entries.push_back(json::Object{{"name", name},
  {"btf_ids", std::move(ids[name])}, {"source", std::move(source[name])}});
 Bindings discover(types);
 json::Object result{{"entries", std::move(entries)}, {"records", discover.records()},
  {"storage", discover.storage()}, {"source_records", std::move(sourceRecords)},
  {"source_storage", std::move(sourceStorage)}};
 std::error_code error;
 raw_fd_ostream output(Output, error);
 if (error) { errs() << error.message() << '\n'; return 1; }
 output << formatv("{0:2}\n", json::Value(std::move(result)));
 output.close();
 return output.has_error();
}
