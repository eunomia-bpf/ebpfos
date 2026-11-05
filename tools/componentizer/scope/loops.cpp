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

// A native loop can depend on global initializers, helpers and an independent
// producer. An identical loop body alone cannot transfer its progress
// assumption. Conservatively compare the complete supplied source module,
// ignoring debug information, source filenames and preparation option tags.
// This can withhold unrelated edits; effects containment is not progress.
static std::string progressCode(Module &module) {
  auto copy = CloneModule(module);
  StripDebugInfo(*copy);
  // Source ownership records survive debug stripping; they are bookkeeping,
  // not part of the loop's source module identity.
  ebpfos::stripSourceScopeRecords(*copy);
  copy->setModuleIdentifier("protocol-progress"); copy->setSourceFileName("");
  DenseMap<MDNode *, MDNode *> normalizedLoops;
  for (auto &function : *copy) {
    function.setMetadata("ebpfos.verifier.scope", nullptr);
    // Debug-scope rebasing duplicates literal loop hints as distinct tuples.
    // Their sharing is immaterial; keep hint values and all scope-bearing
    // metadata, but unique these literal hints in the comparison copy only.
    for (auto &instruction : instructions(function))
      if (auto *loop = instruction.getMetadata(LLVMContext::MD_loop);
          loop && loop->getNumOperands() && loop->getOperand(0) == loop) {
        auto found = normalizedLoops.find(loop);
        if (found != normalizedLoops.end()) {
          instruction.setMetadata(LLVMContext::MD_loop, found->second); continue;
        }
        SmallVector<Metadata *, 8> hints{nullptr};
        for (unsigned i = 1; i < loop->getNumOperands(); ++i) {
          Metadata *item = loop->getOperand(i).get();
          auto *hint = dyn_cast_or_null<MDTuple>(loop->getOperand(i));
          auto *tag = hint && hint->getNumOperands() ? dyn_cast_or_null<MDString>(hint->getOperand(0)) : nullptr;
          if (tag && tag->getString().starts_with("llvm.loop.")) {
            SmallVector<Metadata *, 4> operands; bool literal = true;
            for (const auto &operand : hint->operands()) {
              operands.push_back(operand.get()); literal &= !isa_and_nonnull<MDNode>(operand.get());
            }
            if (literal) item = MDTuple::get(copy->getContext(), operands);
          }
          hints.push_back(item);
        }
        auto *normalized = MDTuple::getDistinct(copy->getContext(), hints);
        normalized->replaceOperandWith(0, normalized); normalizedLoops[loop] = normalized;
        instruction.setMetadata(LLVMContext::MD_loop, normalized);
      }
  }
  std::string text; raw_string_ostream stream(text); copy->print(stream, nullptr);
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
  const bool progress = !Original.empty() && (original == module.get() ||
      progressCode(*original) == progressCode(*module));
  std::error_code error;
  raw_fd_ostream report(Report, error); if (error) return 2;
  std::map<std::string, std::pair<bool, bool>> unchanged;
  unsigned functions = 0, eligible = 0, changed = 0, loopCount = 0;
  for (auto &function : *module) {
    if (function.isDeclaration()) continue;
    ++functions;
    auto before = code(function); auto loops = ebpfos::scope::protocolLoops(function);
    eligible += loops.eligible(); loopCount += loops.loops;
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
        {"assembly_atomic_loops", loops.assemblyAtomic},
        {"call_exit_loops", loops.callExits}, {"assembly_exit_loops", loops.assemblyExits},
        {"unknown_call_exit_loops", loops.unknownCallExits},
        {"unknown_assembly_exit_loops", loops.unknownAssemblyExits},
        {"unknown", loops.unknown}, {"irreducible", loops.irreducible},
        {"debug", loops.debug}, {"conflicting", loops.conflicting},
        {"E_candidate", loops.eligible()}, {"native_progress_preserved", progress},
        {"E_declared", Mode == "E" && loops.eligible() && progress},
        {"E_present", loops.existing || (Mode == "E" && loops.eligible() && progress)},
        {"instructions_unchanged", same}}) << '\n';
  }
  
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
