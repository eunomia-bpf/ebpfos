// SPDX-License-Identifier: GPL-2.0-only
// Inventory one LTO module and clone a direct-call closure for each definition.
#include "llvm/ADT/DenseSet.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/Cloning.h"

#include <algorithm>
#include <memory>
#include <string>
#include <vector>

using namespace llvm;

static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Out("out", cl::Required);
static cl::opt<unsigned> Start("start", cl::init(0));
static cl::opt<unsigned> Count("count", cl::init(0));

struct Closure {
  DenseSet<const GlobalValue *> globals;
  DenseSet<const Function *> functions;

  void visitData(Value *value) {
    if (!value) return;
    value = value->stripPointerCasts();
    if (auto *global = dyn_cast<GlobalValue>(value)) {
      if (isa<Function>(global) || !globals.insert(global).second) return;
      if (auto *variable = dyn_cast<GlobalVariable>(global)) {
        if (variable->hasInitializer()) visitData(variable->getInitializer());
      } else if (auto *alias = dyn_cast<GlobalAlias>(global)) {
        visitData(alias->getAliasee());
      }
    } else if (auto *constant = dyn_cast<Constant>(value)) {
      for (Value *operand : constant->operands()) visitData(operand);
    }
  }

  void visitFunction(Function *function) {
    if (!functions.insert(function).second || function->isDeclaration()) return;
    globals.insert(function);
    for (Instruction &instruction : instructions(function)) {
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (Function *callee = call->getCalledFunction())
          visitFunction(callee);
      for (Value *operand : instruction.operands()) visitData(operand);
    }
  }
};

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  std::unique_ptr<Module> source = parseIRFile(Input, error, context);
  if (!source) { error.print(argv[0], errs()); return 1; }
  for (StringRef name : {"llvm.used", "llvm.compiler.used"})
    if (GlobalVariable *used = source->getGlobalVariable(name, true))
      used->eraseFromParent();
  // Module-level x86 assembler has no owner in a function unit. Calls to its
  // symbols remain declarations and are counted as donor edges below.
  source->setModuleInlineAsm("");
  std::vector<Function *> functions;
  for (Function &function : *source)
    if (!function.isDeclaration() && !function.isIntrinsic())
      functions.push_back(&function);
  sys::fs::create_directories(Out + "/units");
  std::error_code ec;
  raw_fd_ostream manifest(Out + "/functions.tsv", ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  manifest << "id\tfunction\tsource\tinternal_calls\tdonor_calls\tindirect_calls\tasm_sites\tclosure_defs\tunit\n";
  for (unsigned index = 0; index < functions.size(); ++index) {
    Function *function = functions[index];
    unsigned internalCalls = 0, donorCalls = 0, indirectCalls = 0, asmSites = 0;
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        if (Function *callee = call->getCalledFunction()) {
          if (!callee->isIntrinsic())
            (callee->isDeclaration() ? donorCalls : internalCalls)++;
        } else if (isa<InlineAsm>(call->getCalledOperand())) {
          asmSites++;
        } else {
          indirectCalls++;
        }
      }
    Closure closure;
    bool selected = Count && index >= Start && index - Start < Count;
    if (selected) closure.visitFunction(function);
    std::string file = "";
    if (DISubprogram *debug = function->getSubprogram())
      file = debug->getFilename().str();
    std::string unit = "";
    if (selected) {
      unit = Out + "/units/" + std::to_string(index) + ".bc";
      ValueToValueMapTy map;
      auto clone = CloneModule(*source, map, [&](const GlobalValue *global) {
        return closure.globals.contains(global);
      });
      for (auto it = clone->begin(); it != clone->end();) {
        Function &candidate = *it++;
        if (candidate.isDeclaration() && candidate.use_empty())
          candidate.eraseFromParent();
      }
      for (auto it = clone->global_begin(); it != clone->global_end();) {
        GlobalVariable &candidate = *it++;
        if (candidate.isDeclaration() && candidate.use_empty())
          candidate.eraseFromParent();
      }
      if (verifyModule(*clone, &errs())) {
        errs() << "invalid unit " << index << ' ' << function->getName() << '\n';
        unit.clear();
      } else {
        raw_fd_ostream output(unit, ec, sys::fs::OF_None);
        if (ec) { errs() << ec.message() << '\n'; return 1; }
        WriteBitcodeToFile(*clone, output);
      }
    }
    manifest << index << '\t' << function->getName() << '\t' << file << '\t'
             << internalCalls << '\t' << donorCalls << '\t'
             << indirectCalls << '\t' << asmSites << '\t'
             << closure.globals.size() << '\t'
             << unit << '\n';
    if (index % 1000 == 0)
      errs() << "inventory " << index << '/' << functions.size() << '\n';
  }
  outs() << "functions=" << functions.size() << " units="
         << std::min<unsigned>(static_cast<unsigned>(Count), functions.size() - std::min<unsigned>(static_cast<unsigned>(Start),
              static_cast<unsigned>(functions.size()))) << '\n';
}
