// SPDX-License-Identifier: GPL-2.0-only
// Discover binding shapes, without an interface-name list or an admission gate.
#include "source_bindings.h"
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
  for (auto &record : ebpfos::SourceBindings::records(*module)) sourceRecords.push_back(std::move(record));
  for (auto &record : ebpfos::SourceBindings::storage(*module)) sourceStorage.push_back(std::move(record));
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
