// SPDX-License-Identifier: GPL-2.0-only
// Compare serialized compiler inputs, including ordinary SSA use-list order.
// Detailed LLVM hashes are diagnostics, not an equivalence proof or admission.
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/StructuralHash.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/SourceMgr.h>
#include <map>
#include <vector>

using namespace llvm;
static cl::opt<std::string> Before("before", cl::Required), After("after", cl::Required),
    Names("names", cl::Required), Report("report", cl::Required), Frozen("frozen", cl::Required);
using Order = std::vector<std::vector<std::pair<unsigned, unsigned>>>;
static Order uses(Function &function) {
  DenseMap<const Value *, unsigned> ids;
  std::vector<const Value *> values;
  auto add = [&](const Value *value) { ids[value] = values.size(); values.push_back(value); };
  for (auto &argument : function.args()) add(&argument);
  for (auto &block : function) {
    add(&block);
    for (auto &instruction : block) if (!isa<DbgInfoIntrinsic>(instruction)) add(&instruction);
  }
  Order result;
  for (auto *value : values) {
    std::vector<std::pair<unsigned, unsigned>> order;
    for (const Use &use : value->uses()) {
      auto found = ids.find(use.getUser());
      if (found != ids.end()) order.emplace_back(found->second, use.getOperandNo());
    }
    result.push_back(std::move(order));
  }
  return result;
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext contextA, contextB; SMDiagnostic diagnostic;
  auto before = parseIRFile(Before, diagnostic, contextA);
  auto after = parseIRFile(After, diagnostic, contextB);
  if (!before || !after) { diagnostic.print(argv[0], errs()); return 2; }
  std::error_code error; raw_fd_ostream report(Report, error); if (error) return 2;
  std::map<std::string, std::pair<bool, bool>> results;
  unsigned functions = 0, changedHash = 0, changedOrder = 0;
  for (auto &original : *before) {
    if (original.isDeclaration()) continue;
    auto *candidate = after->getFunction(original.getName());
    bool hash = candidate && !candidate->isDeclaration() &&
        StructuralHash(original, true) == StructuralHash(*candidate, true);
    bool order = candidate && !candidate->isDeclaration() && uses(original) == uses(*candidate);
    ++functions; changedHash += !hash; changedOrder += !order;
    results[original.getName().str()] = {hash, order};
    report << json::Value(json::Object{{"function", original.getName()},
        {"present", candidate && !candidate->isDeclaration()},
        {"detailed_IR_hash_equal", hash}, {"ordinary_SSA_use_order_equal", order}}) << '\n';
  }
  auto buffer = MemoryBuffer::getFile(Names); if (!buffer) return 2;
  auto parsed = json::parse((*buffer)->getBuffer());
  if (!parsed) { consumeError(parsed.takeError()); return 2; }
  auto *groups = parsed->getAsObject(); if (!groups) return 2;
  raw_fd_ostream frozen(Frozen, error); if (error) return 2;
  frozen << "name_list,names,present,hash_changes,use_order_changes,scope\n";
  for (auto &group : *groups) {
    auto *names = group.second.getAsArray(); if (!names) return 2;
    unsigned present = 0, hashes = 0, orders = 0;
    for (auto &value : *names) {
      auto name = value.getAsString(); if (!name) return 2;
      auto found = results.find(name->str()); if (found == results.end()) continue;
      ++present; hashes += !found->second.first; orders += !found->second.second;
    }
    frozen << group.first << ',' << names->size() << ',' << present << ',' << hashes
           << ',' << orders << ",serialized source diagnostic; no admission or binding replay\n";
  }
  outs() << json::Value(json::Object{{"functions", functions}, {"hash_changes", changedHash},
      {"use_order_changes", changedOrder}, {"new_verifier_runs", 0}}) << '\n';
  return 0;
}
