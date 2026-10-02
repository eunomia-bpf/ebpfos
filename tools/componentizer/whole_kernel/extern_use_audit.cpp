// SPDX-License-Identifier: GPL-2.0-only
// Classify first missing BTF symbols by their exact linked-IR uses.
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
#include <vector>

using namespace llvm;

static void operandGlobals(const Value *value,
                           SmallPtrSetImpl<const GlobalValue *> &found) {
  if (auto *global = dyn_cast<GlobalValue>(value)) {
    found.insert(global);
  } else if (auto *constant = dyn_cast<Constant>(value)) {
    for (const Use &operand : constant->operands())
      operandGlobals(operand.get(), found);
  }
}

static bool dependencyPath(const Value *value, const Value *target,
                           SmallPtrSetImpl<const Value *> &seen,
                           std::vector<std::string> &path) {
  if (!seen.insert(value).second) return false;
  if (auto *global = dyn_cast<GlobalValue>(value)) {
    path.push_back(global->getName().str());
    if (value == target) return true;
    if (auto *variable = dyn_cast<GlobalVariable>(global)) {
      if (variable->hasInitializer() &&
          dependencyPath(variable->getInitializer(), target, seen, path))
        return true;
    } else if (auto *alias = dyn_cast<GlobalAlias>(global)) {
      if (dependencyPath(alias->getAliasee(), target, seen, path))
        return true;
    }
    path.pop_back();
  } else if (auto *constant = dyn_cast<Constant>(value)) {
    for (const Use &operand : constant->operands())
      if (dependencyPath(operand.get(), target, seen, path)) return true;
  }
  return false;
}

static StringRef useKind(const Instruction &instruction, unsigned operand) {
  if (isa<ICmpInst>(instruction)) return "compare_address";
  if (isa<LoadInst>(instruction)) return "read_value";
  if (isa<StoreInst>(instruction))
    return operand == 0 ? "store_address" : "write_value";
  if (isa<GetElementPtrInst>(instruction)) return "field_address";
  if (isa<CallBase>(instruction)) return "call_or_pass";
  return instruction.getOpcodeName();
}

static std::string instructionText(const Instruction &instruction) {
  std::string text;
  raw_string_ostream stream(text);
  instruction.print(stream);
  for (char &letter : text)
    if (letter == '\t' || letter == '\n') letter = ' ';
  if (text.size() > 240) text.resize(240);
  return text;
}

int main(int argc, char **argv) {
  if (argc != 4) {
    errs() << "usage: extern_use_audit IR EXTERNS_TSV OUT_TSV\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  std::ifstream input(argv[2]);
  std::ofstream output(argv[3]);
  if (!input || !output) { errs() << "cannot open TSV\n"; return 1; }
  output << "id\troot\tmissing_symbol\tir_class\treferencing_function\t"
            "operand_global\tdependency_path\tuse\tinstruction\n";

  std::string line;
  std::getline(input, line);
  while (std::getline(input, line)) {
    SmallVector<StringRef, 4> columns;
    StringRef(line).split(columns, '\t');
    if (columns.size() != 4) { errs() << "invalid extern row\n"; return 1; }
    Function *root = module->getFunction(columns[1]);
    if (!root || root->isDeclaration()) {
      errs() << "missing root " << columns[1] << '\n';
      return 1;
    }
    const Value *symbol = module->getNamedValue(columns[2]);

    std::set<std::tuple<std::string, std::string, std::string, std::string,
                        std::string>> uses;
    SmallVector<Function *, 32> pending{root};
    SmallPtrSet<const Function *, 32> visited;
    while (!pending.empty()) {
      Function *function = pending.pop_back_val();
      if (!visited.insert(function).second) continue;
      for (const Instruction &instruction : instructions(function)) {
        if (auto *call = dyn_cast<CallBase>(&instruction))
          if (Function *callee = call->getCalledFunction())
            if (!callee->isDeclaration()) pending.push_back(callee);
        for (unsigned i = 0; i < instruction.getNumOperands(); ++i) {
          SmallPtrSet<const GlobalValue *, 4> globals;
          operandGlobals(instruction.getOperand(i), globals);
          for (const GlobalValue *global : globals) {
            if (!symbol) continue;
            SmallPtrSet<const Value *, 16> seen;
            std::vector<std::string> path;
            if (!dependencyPath(global, symbol, seen, path)) continue;
            std::string joined;
            for (const std::string &name : path) {
              if (!joined.empty()) joined += " -> ";
              joined += name;
            }
            uses.insert({function->getName().str(), global->getName().str(),
                         joined, useKind(instruction, i).str(),
                         instructionText(instruction)});
          }
        }
      }
    }
    for (const auto &[function, global, path, use, instruction] : uses)
      output << columns[0].str() << '\t' << columns[1].str() << '\t'
             << columns[2].str() << '\t' << columns[3].str() << '\t'
             << function << '\t' << global << '\t' << path << '\t'
             << use << '\t' << instruction << '\n';
    if (uses.empty())
      output << columns[0].str() << '\t' << columns[1].str() << '\t'
             << columns[2].str() << '\t' << columns[3].str()
             << "\t\t\t\tno_ir_use\t\n";
  }
}
