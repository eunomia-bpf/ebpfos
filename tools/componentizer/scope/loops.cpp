// SPDX-License-Identifier: GPL-2.0-only
// Experimental source-loop contract selection. No executable instruction edit.
#include "protocol_loops.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/Utils/Cloning.h>

using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Report("report", cl::Required),
    Mode("mode", cl::init("inventory")), Output("output", cl::init("")),
    Original("original", cl::init("")),
    Names("names", cl::init("")), Frozen("frozen", cl::init(""));

using Code = std::vector<std::pair<const Instruction *, std::vector<const Value *>>>;
static Code code(Function &function) {
  Code result;
  for (auto &instruction : instructions(function)) {
    if (isa<DbgInfoIntrinsic>(instruction)) continue;
    std::vector<const Value *> values;
    for (auto &operand : instruction.operands()) values.push_back(operand.get());
    result.emplace_back(&instruction, std::move(values));
  }
  return result;
}

// A progress assumption for native source is not transferable to arbitrary
// changed code. Be conservative: require the complete source instruction body
// to remain identical, ignoring debug information and preparation option tags.
// Wider source-effect containment alone does not preserve loop termination.
static std::string progressBody(Function &function) {
  ValueToValueMapTy values;
  auto *copy = CloneFunction(&function, values);
  copy->removeFromParent();
  Module temporary("protocol-progress", function.getContext());
  temporary.setDataLayout(function.getParent()->getDataLayout());
  temporary.setTargetTriple(function.getParent()->getTargetTriple());
  temporary.getFunctionList().push_back(copy); copy->setName(function.getName());
  stripDebugInfo(*copy); copy->setMetadata("ebpfos.verifier.scope", nullptr);
  std::string text; raw_string_ostream stream(text); copy->print(stream);
  return text;
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  if ((Mode != "inventory" && Mode != "E") ||
      (Mode == "E" && (Output.empty() || Original.empty())) ||
      Names.empty() != Frozen.empty()) return 2;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(Input, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  LLVMContext originalContext;
  std::unique_ptr<Module> originalModule;
  Module *original = module.get();
  if (!Original.empty() && Original != Input) {
    originalModule = parseIRFile(Original, diagnostic, originalContext);
    if (!originalModule) { diagnostic.print(argv[0], errs()); return 2; }
    original = originalModule.get();
  }
  std::error_code error;
  raw_fd_ostream report(Report, error); if (error) return 2;
  std::map<std::string, std::pair<bool, bool>> unchanged;
  unsigned functions = 0, eligible = 0, changed = 0, loopCount = 0;
  for (auto &function : *module) {
    if (function.isDeclaration()) continue;
    ++functions;
    auto before = code(function); auto loops = ebpfos::scope::protocolLoops(function);
    eligible += loops.eligible(); loopCount += loops.loops;
    auto *native = original->getFunction(function.getName());
    bool progress = !Original.empty() && (original == module.get() ||
        (native && !native->isDeclaration() &&
         module->getTargetTriple() == original->getTargetTriple() &&
         module->getDataLayoutStr() == original->getDataLayoutStr() &&
         progressBody(*native) == progressBody(function)));
    if (Mode == "E" && loops.existing && !progress) {
      errs() << "existing loop contract does not match native source: "
             << function.getName() << '\n';
      return 3;
    }
    if (Mode == "E" && loops.eligible() && progress) {
      ebpfos::scope::declareProtocolLoops(function); ++changed;
    }
    bool same = before == code(function);
    if (!same) { errs() << "executable operands changed\n"; return 3; }
    unchanged[function.getName().str()] = {same, loops.eligible()};
    report << json::Value(json::Object{{"function", function.getName()},
        {"loops", loops.loops}, {"finite", loops.finite},
        {"observed", loops.observed}, {"atomic", loops.atomic}, {"walks", loops.walks},
        {"unknown", loops.unknown}, {"irreducible", loops.irreducible},
        {"debug", loops.debug}, {"conflicting", loops.conflicting},
        {"E_candidate", loops.eligible()}, {"native_progress_preserved", progress},
        {"E_declared", Mode == "E" && loops.eligible() && progress},
        {"instructions_unchanged", same}}) << '\n';
  }
  if (verifyModule(*module, &errs())) return 3;
  if (!Output.empty()) {
    raw_fd_ostream output(Output, error); if (error) return 2;
    WriteBitcodeToFile(*module, output, /* ShouldPreserveUseListOrder */ true);
  }
  if (!Names.empty()) {
    auto buffer = MemoryBuffer::getFile(Names); if (!buffer) return 2;
    auto parsed = json::parse((*buffer)->getBuffer());
    if (!parsed) { consumeError(parsed.takeError()); return 2; }
    auto *groups = parsed->getAsObject(); if (!groups) return 2;
    raw_fd_ostream frozen(Frozen, error); if (error) return 2;
    frozen << "name_list,names,present,unchanged,E_candidates,losses,scope\n";
    for (auto &group : *groups) {
      auto *names = group.second.getAsArray(); if (!names) return 2;
      unsigned present = 0, same = 0, candidates = 0;
      for (auto &entry : *names) {
        auto name = entry.getAsString(); if (!name) return 2;
        auto found = unchanged.find(name->str()); if (found == unchanged.end()) continue;
        ++present; same += found->second.first; candidates += found->second.second;
      }
      frozen << group.first << ',' << names->size() << ',' << present << ',' << same
             << ',' << candidates << ',' << names->size() - same
             << ",source instruction/operand comparison; no admission or binding replay\n";
    }
  }
  report.close();
  outs() << json::Value(json::Object{{"functions", functions}, {"loops", loopCount},
      {"E_candidates", eligible}, {"E_declared", changed},
      {"mode", Mode.getValue()}, {"instruction_changes", 0}}) << '\n';
  return error ? 2 : 0;
}
