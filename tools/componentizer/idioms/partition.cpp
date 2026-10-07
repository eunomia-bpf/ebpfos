// SPDX-License-Identifier: GPL-2.0-only
// Analysis-only partition of LLVM structure inventory with measured call edges.
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <fstream>
#include <map>
#include <numeric>
#include <set>
#include <string>
#include <tuple>
#include <vector>
using namespace llvm;
using Names = std::set<std::string>;
using Weight = unsigned long long;
struct Body {
  std::string name, unit;
  Names fields, globals;
  unsigned instructions, unknown;
};
struct Edge { unsigned caller, callee; Weight count; };
struct Groups {
  std::vector<unsigned> parent;
  explicit Groups(unsigned n) : parent(n) { std::iota(parent.begin(), parent.end(), 0); }
  unsigned find(unsigned x) { return parent[x] == x ? x : parent[x] = find(parent[x]); }
  void join(unsigned a, unsigned b) { a = find(a); b = find(b); parent[std::max(a,b)] = std::min(a,b); }
};
Names names(const json::Object &object, StringRef key) {
  Names result;
  if (auto *array = object.getArray(key))
    for (const auto &item : *array) if (auto name = item.getAsString()) result.insert(name->str());
  return result;
}
json::Array array(const Names &values) {
  json::Array out;
  for (const auto &value : values) out.push_back(value);
  return out;
}
json::Object snapshot(Groups groups, const std::vector<Body> &bodies,
                      const std::vector<Edge> &edges) {
  std::map<unsigned, Names> members, units;
  std::map<unsigned, Weight> sizes;
  std::map<std::string, Names> fields, globals;
  Weight unknown = 0, cross = 0, total = 0;
  for (unsigned i = 0; i < bodies.size(); ++i) {
    unsigned id = groups.find(i);
    std::string component = bodies[id].name;
    members[id].insert(bodies[i].name);
    units[id].insert(bodies[i].unit);
    sizes[id] += bodies[i].instructions;
    unknown += bodies[i].unknown;
    for (const auto &field : bodies[i].fields) fields[field].insert(component);
    for (const auto &global : bodies[i].globals) globals[global].insert(component);
  }
  for (const auto &edge : edges) {
    total += edge.count;
    if (groups.find(edge.caller) != groups.find(edge.callee)) cross += edge.count;
  }
  json::Array components, sharedFields, sharedGlobals;
  for (const auto &[id, functions] : members)
    components.push_back(json::Object{{"id", bodies[id].name}, {"units", array(units[id])},
      {"functions", array(functions)}, {"ir_instructions", (int64_t)sizes[id]}});
  for (const auto &[field, writers] : fields)
    if (writers.size() > 1) sharedFields.push_back(json::Object{{"ir_path",field},{"components",array(writers)}});
  for (const auto &[global, writers] : globals)
    if (writers.size() > 1) sharedGlobals.push_back(json::Object{{"global",global},{"components",array(writers)}});
  return json::Object{{"components",std::move(components)}, {"cross_calls",(int64_t)cross},
    {"mapped_calls",(int64_t)total}, {"shared_ir_paths",std::move(sharedFields)},
    {"shared_global_objects",std::move(sharedGlobals)}, {"unresolved_write_sites",(int64_t)unknown}};
}
int main(int argc, char **argv) {
  if (argc != 4) { errs() << "usage: partition STRUCTURE.json EDGES.tsv OUTPUT.json\n"; return 2; }
  auto input = MemoryBuffer::getFile(argv[1]);
  if (!input) { errs() << input.getError().message(); return 2; }
  auto parsed = json::parse((*input)->getBuffer());
  if (!parsed) { errs() << toString(parsed.takeError()); return 2; }
  auto *object = parsed->getAsObject();
  auto *functions = object ? object->getArray("functions") : nullptr;
  if (!functions) { errs() << "structure functions missing\n"; return 2; }
  std::vector<Body> bodies;
  for (const auto &value : *functions) {
    const auto *record = value.getAsObject();
    if (!record || record->getBoolean("declaration").value_or(true)) continue;
    std::string name = record->getString("function").value_or("").str();
    std::string file = record->getString("unit_file").value_or("").str();
    if (file.empty()) file = record->getString("file").value_or("").str();
    if (file.empty()) file = "unassigned:" + name;
    bodies.push_back({name, file, names(*record,"written_fields"), names(*record,"written_globals"),
      (unsigned)record->getInteger("ir_instructions").value_or(0),
      (unsigned)record->getInteger("unresolved_write_sites").value_or(0)});
  }
  std::sort(bodies.begin(),bodies.end(),[](const Body &a,const Body &b){return a.name < b.name;});
  std::map<std::string,unsigned> indices, unitHead;
  Groups initial(bodies.size());
  for (unsigned i = 0; i < bodies.size(); ++i) {
    indices[bodies[i].name] = i;
    auto [position, inserted] = unitHead.emplace(bodies[i].unit, i);
    if (!inserted) initial.join(position->second, i);
  }
  std::vector<Edge> edges;
  std::ifstream stream(argv[2]);
  if (!stream) { errs() << "cannot open measured edges\n"; return 2; }
  std::string caller, callee; Weight count, unknown = 0;
  while (stream >> caller >> callee >> count) {
    auto a = indices.find(caller), b = indices.find(callee);
    if (a == indices.end() || b == indices.end()) { unknown += count; continue; }
    edges.push_back({a->second,b->second,count});
  }
  if (!stream.eof()) { errs() << "invalid measured edge row\n"; return 2; }
  Groups refined = initial;
  json::Array merges;
  // Merge a pair only when their edge is a majority of both groups' observed
  // incident traffic (including internal calls). This is a locality heuristic, not an authority check.
  for (;;) {
    std::map<std::pair<unsigned,unsigned>,Weight> pairs;
    std::map<unsigned,Weight> traffic;
    for (const auto &edge : edges) {
      auto a = refined.find(edge.caller), b = refined.find(edge.callee);
      traffic[a] += edge.count;
      if (a == b) continue;
      traffic[b] += edge.count;
      auto [first,second] = std::minmax(a,b);
      pairs[{first,second}] += edge.count;
    }
    Weight best = 0; unsigned a = 0, b = 0;
    for (const auto &[pair,weight] : pairs)
      if (weight > std::max(traffic[pair.first],traffic[pair.second]) / 2 && weight > best) {
        best = weight; a = pair.first; b = pair.second;
      }
    if (!best) break;
    merges.push_back(json::Object{{"first",bodies[a].name},{"second",bodies[b].name},
      {"calls",(int64_t)best}});
    refined.join(a,b);
  }
  json::Array interfaces;
  if (auto *tables = object->getArray("interfaces"))
    for (const auto &value : *tables) {
      auto *table = value.getAsObject(); Names groups;
      for (const auto &entry : names(*table,"entries"))
        if (auto i = indices.find(entry); i != indices.end()) groups.insert(bodies[refined.find(i->second)].name);
      interfaces.push_back(json::Object{{"table",table->getString("global").value_or("")},
        {"components",array(groups)}});
    }
  std::error_code error;
  raw_fd_ostream output(argv[3],error);
  if (error) { errs() << error.message(); return 2; }
  output << formatv("{0:2}\n",json::Value(json::Object{{"schema",1},
    {"initial",snapshot(initial,bodies,edges)}, {"refined",snapshot(refined,bodies,edges)},
    {"unmapped_calls",(int64_t)unknown}, {"merges",std::move(merges)},
    {"interface_components",std::move(interfaces)}}));
}
