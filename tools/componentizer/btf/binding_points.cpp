// SPDX-License-Identifier: GPL-2.0-only
// Discover binding shapes, without an interface-name list or an admission gate.
#define EBPFOS_BTF_BINDINGS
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


int main(int argc, char **argv) {
 cl::ParseCommandLineOptions(argc, argv);
 btf *types = btf__parse(Input.c_str(), nullptr);
 if (libbpf_get_error(types)) { errs() << "binding-points: cannot read BTF\n"; return 1; }
 struct Guard { btf *b; ~Guard() { btf__free(b); } } guard{types};
 std::map<std::string, json::Array> ids;
 ebpfos::BTFBindings discover(types);
 for (auto &entry : discover.entries()) {
  auto &row = *entry.getAsObject();
  ids[row.getString("name")->str()] = std::move(*row.getArray("btf_ids"));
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
