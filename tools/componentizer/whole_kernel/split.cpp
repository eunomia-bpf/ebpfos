// SPDX-License-Identifier: GPL-2.0-only
// Per-function compilation units, or complete source closures for diagnostics.
#include "../static_calls/binding.h"
#include "../native_set/extracted_declarations.h"
#include "../component_link/code_dependencies.h"
#include "../idioms/stock_helper_reads.h"
#include "llvm/ADT/DenseSet.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
#include <set>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Out("out", cl::Required);
static cl::opt<unsigned> Start("start", cl::init(0));
static cl::opt<unsigned> Count("count", cl::init(0));
static cl::opt<std::string> SelectionFile("selection-file", cl::init(""));
static cl::opt<bool> Closure("closure", cl::init(false),
    cl::desc("Retain the root's direct source callee closure instead of one function"));

static Function *direct(Value *value) {
  value = value->stripPointerCasts();
  if (auto *alias = dyn_cast<GlobalAlias>(value)) value = alias->getAliaseeObject();
  return dyn_cast_or_null<Function>(value);
}
static void visit(Function *function, DenseSet<const GlobalValue *> &members,
                  component_link::CodeDependencies &dependencies) {
  if (!function || !members.insert(function).second) return;
  if (auto *record = ebpfos::binding(*function)) {
    for (auto *target : ebpfos::bindingTargets(*record)) visit(target, members, dependencies);
    return;
  }
  if (function->isDeclaration()) { members.erase(function); return; }
  for (auto *target : dependencies.forFunction(*function)) visit(target, members, dependencies);
  for (Instruction &instruction : instructions(function))
    if (auto *call = dyn_cast<CallBase>(&instruction)) {
      if (auto *record = call->getMetadata("ebpfos.binding"))
        for (auto *target : ebpfos::bindingTargets(*record)) visit(target, members, dependencies);
      visit(direct(call->getCalledOperand()), members, dependencies);
    }
}
int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto source = parseIRFile(Input, diagnostic, context);
  if (!source) { diagnostic.print(argv[0], errs()); return 1; }
  // Direct source aliases name the same compiled body, never an address in
  // a native image. Canonicalize them before cutting the definition graph.
  SmallVector<GlobalAlias *> aliases;
  for (GlobalAlias &alias : source->aliases())
    if (isa<Function>(alias.getAliaseeObject())) aliases.push_back(&alias);
  for (GlobalAlias *alias : aliases) {
    alias->replaceAllUsesWith(alias->getAliasee());
    alias->eraseFromParent();
  }
  std::set<unsigned> selected;
  if (!SelectionFile.empty()) {
    std::ifstream input(SelectionFile);
    unsigned id;
    if (!input) { errs() << "cannot open selection file\n"; return 1; }
    while (input >> id) selected.insert(id);
    if (!input.eof()) { errs() << "invalid selection ID\n"; return 1; }
  }
  std::error_code ec = sys::fs::create_directories(Out);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  raw_fd_ostream manifest(Out + "/functions.tsv", ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  manifest << "id\tfunction\tsource\tinternal_calls\tinternal_callees\tindirect_calls\tasm_sites\tclosure_defs\tunit\n";
  DenseMap<const Function *, unsigned> ids;
  unsigned nextId = 0;
  for (Function &function : *source)
    if (!function.isDeclaration() && !function.isIntrinsic()) ids[&function] = nextId++;
  unsigned id = 0;
  component_link::CodeDependencies dependencies;
  for (Function &root : *source) {
    if (root.isDeclaration() || root.isIntrinsic()) continue;
    const unsigned index = id++;
    unsigned calls = 0, indirect = 0, assembly = 0;
    std::set<unsigned> callees;
    for (auto *target : dependencies.forFunction(root))
      if (!target->isDeclaration()) callees.insert(ids.lookup(target));
    for (Instruction &instruction : instructions(root)) {
      auto *call = dyn_cast<CallBase>(&instruction);
      if (!call) continue;
      if (call->isInlineAsm()) { ++assembly; continue; }
      Function *callee = direct(call->getCalledOperand());
      if (!callee) { if (!ebpfos::stockScalarHelperRead(*call)) ++indirect; continue; }
      if (!callee->isIntrinsic() && !callee->isDeclaration()) {
        ++calls; callees.insert(ids.lookup(callee));
      }
    }
    bool extract = SelectionFile.empty() ? index >= Start && (!Count || index - Start < Count)
                                         : selected.count(index);
    std::string unit;
    unsigned definitions = 0;
    if (extract) {
      DenseSet<const GlobalValue *> members;
      if (Closure) visit(&root, members, dependencies); else members.insert(&root);
      for (auto *member : members)
        if (auto *function = dyn_cast<Function>(member)) definitions += !function->isDeclaration();
      ValueToValueMapTy map;
      auto module = CloneModule(*source, map, [&](const GlobalValue *global) {
        // Data belongs to component assembly. No absolute native address is
        // installed, and outside code remains an ordinary unresolved symbol.
        return !isa<Function>(global) || members.contains(global);
      });
      for (Function &function : *module) {
        if (function.isDeclaration()) {
          function.setLinkage(GlobalValue::ExternalLinkage);
          if (!ebpfos::native_set::preserveExtractedDeclaration(
                  *source->getFunction(function.getName()), function))
            function.setSection("");
        } else {
          function.setLinkage(function.getName() == root.getName()
              ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage);
          // An existing entry section is part of the root's program type.
          // In particular, a compiled eBPF test driver must remain a syscall
          // program when its source closure is extracted.
          function.setSection(function.getName() == root.getName() && root.hasSection()
              ? root.getSection() : StringRef(".text"));
        }
      }
      for (StringRef name : {"llvm.used", "llvm.compiler.used"})
        if (auto *global = module->getGlobalVariable(name, true)) global->eraseFromParent();
      if (verifyModule(*module, &errs())) return 1;
      unit = Out + "/" + std::to_string(index) + ".bc";
      raw_fd_ostream output(unit, ec, sys::fs::OF_None);
      if (ec) { errs() << ec.message() << '\n'; return 1; }
      WriteBitcodeToFile(*module, output);
    }
    std::string file;
    if (auto *debug = root.getSubprogram()) file = debug->getFilename().str();
    manifest << index << '\t' << root.getName() << '\t' << file << '\t'
             << calls << '\t';
    bool first = true;
    for (unsigned callee : callees) {
      if (!first) manifest << ',';
      manifest << callee; first = false;
    }
    manifest << '\t' << indirect << '\t'
             << assembly << '\t' << definitions << '\t' << unit << '\n';
  }
}
