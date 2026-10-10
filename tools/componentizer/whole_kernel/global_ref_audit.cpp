// SPDX-License-Identifier: GPL-2.0-only
// Find how a function uses a global whose initializer references a callback.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"

#include <fstream>
#include <set>
#include <string>
#include <tuple>

using namespace llvm;

static void globalsIn(const Value *value,
                      SmallPtrSetImpl<const GlobalVariable *> &found,
                      SmallPtrSetImpl<const Value *> &seen) {
  if (!value || !seen.insert(value).second) return;
  if (auto *global = dyn_cast<GlobalVariable>(value->stripPointerCasts())) {
    found.insert(global);
  } else if (auto *constant = dyn_cast<Constant>(value)) {
    for (const Use &operand : constant->operands())
      globalsIn(operand.get(), found, seen);
  }
}

static bool contains(const Value *value, const Value *target,
                     SmallPtrSetImpl<const Value *> &seen) {
  if (value == target) return true;
  if (!value || !seen.insert(value).second) return false;
  if (auto *constant = dyn_cast<Constant>(value))
    for (const Use &operand : constant->operands())
      if (contains(operand.get(), target, seen)) return true;
  return false;
}

// An instruction may pass a callback directly without storing it in a table.
// Do not descend into global initializers here; those are reported separately.
static bool directFunctionUse(const Value *value, const Function *target,
                              SmallPtrSetImpl<const Value *> &seen) {
  if (value == target) return true;
  if (!value || !seen.insert(value).second || isa<GlobalVariable>(value))
    return false;
  if (auto *constant = dyn_cast<Constant>(value))
    for (const Use &operand : constant->operands())
      if (directFunctionUse(operand.get(), target, seen)) return true;
  return false;
}

static StringRef useKind(const Instruction &instruction, unsigned operand) {
  if (isa<ICmpInst>(instruction)) return "compare_address";
  if (auto *store = dyn_cast<StoreInst>(&instruction))
    return operand == 0 ? "store_address" : "write_global";
  if (isa<LoadInst>(instruction)) return "read_global";
  if (isa<GetElementPtrInst>(instruction)) return "field_address";
  if (isa<CallBase>(instruction)) return "pass_or_call_address";
  return instruction.getOpcodeName();
}

int main(int argc, char **argv) {
  bool transitive = argc == 5 && StringRef(argv[4]) == "--transitive";
  if (argc != 4 && !transitive) {
    errs() << "usage: global_ref_audit IR EXTERNS_TSV OUT_TSV [--transitive]\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  std::ifstream input(argv[2]);
  std::ofstream output(argv[3]);
  if (!input || !output) { errs() << "cannot open TSV\n"; return 1; }
  output << "id\tfunction\tmissing_symbol\tparent_global\troot_ir_use";
  if (transitive) output << "\tuse_function";
  output << '\n';

  std::string line;
  std::getline(input, line); // Header from audit_externs.py.
  while (std::getline(input, line)) {
    SmallVector<StringRef, 4> columns;
    StringRef(line).split(columns, '\t');
    if (columns.size() != 4 || columns[3] != "same_ir_function") continue;
    Function *root = module->getFunction(columns[1]);
    Function *target = module->getFunction(columns[2]);
    // The source use of an imported callback is observable without its body.
    // File assembly can supply that body later; requiring it here prevents
    // this diagnostic from explaining the very import it is tracing.
    if (!root || !target || root->isDeclaration()) {
      errs() << "missing defined root or callback symbol in " << line << '\n';
      return 1;
    }
    std::set<std::tuple<std::string, std::string, std::string>> uses;
    SmallPtrSet<const Function *, 32> visited;
    SmallVector<const Function *, 32> pending{root};
    while (!pending.empty()) {
      const Function *function = pending.pop_back_val();
      if (!visited.insert(function).second) continue;
      for (const Instruction &instruction : instructions(function)) {
        if (transitive)
          if (const auto *call = dyn_cast<CallBase>(&instruction))
            if (const Function *callee = call->getCalledFunction())
              if (!callee->isDeclaration()) pending.push_back(callee);
        for (unsigned i = 0; i < instruction.getNumOperands(); ++i) {
          if (transitive) {
            SmallPtrSet<const Value *, 8> directSeen;
            if (directFunctionUse(instruction.getOperand(i), target, directSeen))
              uses.insert({"", useKind(instruction, i).str(),
                           function->getName().str()});
          }
          SmallPtrSet<const GlobalVariable *, 4> globals;
          SmallPtrSet<const Value *, 8> seen;
          globalsIn(instruction.getOperand(i), globals, seen);
          for (const GlobalVariable *global : globals) {
            SmallPtrSet<const Value *, 8> initializerSeen;
            if (global->hasInitializer() &&
                contains(global->getInitializer(), target, initializerSeen))
              uses.insert({global->getName().str(),
                           useKind(instruction, i).str(), function->getName().str()});
          }
        }
      }
      if (!transitive) break;
    }
    for (const auto &[global, kind, function] : uses) {
      output << columns[0].str() << '\t' << columns[1].str() << '\t'
             << columns[2].str() << '\t' << global << '\t' << kind;
      if (transitive) output << '\t' << function;
      output << '\n';
    }
    if (uses.empty())
      output << columns[0].str() << '\t' << columns[1].str() << '\t'
             << columns[2].str() << "\t\t"
             << (transitive ? "no_reachable_use\t" : "no_direct_root_use") << '\n';
  }
}
