// SPDX-License-Identifier: GPL-2.0-only
// Inventory low pointer-tag masks in defined roots, preserving origin limits.
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <llvm/Transforms/Utils/Local.h>
#include <fstream>
#include <set>
#include <string>

using namespace llvm;

static const Value *pointerOrigin(const Value *value, unsigned depth = 0) {
  if (depth > 12) return nullptr;
  if (auto *cast = dyn_cast<PtrToIntInst>(value)) return cast->getPointerOperand();
  if (auto *operation = dyn_cast<BinaryOperator>(value)) {
    if (operation->getOpcode() != Instruction::And &&
        operation->getOpcode() != Instruction::Or) return nullptr;
    if (auto *pointer = pointerOrigin(operation->getOperand(0), depth + 1))
      return pointer;
    return pointerOrigin(operation->getOperand(1), depth + 1);
  }
  return nullptr;
}

int main(int argc, char **argv) {
  if (argc != 3) {
    errs() << "usage: pointer_tag_inventory IR ROOT_FUNCTIONS\n";
    return 2;
  }
  std::ifstream selection(argv[2]);
  std::set<std::string> roots;
  for (std::string name; std::getline(selection, name);) roots.insert(name);
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  outs() << "function\top\tmask\tline\torigin\tknown_alignment\tpointer_use\n";
  for (Function &function : *module) {
    if (!roots.count(function.getName().str()) || function.isDeclaration()) continue;
    for (BasicBlock &block : function) for (Instruction &instruction : block) {
      auto *operation = dyn_cast<BinaryOperator>(&instruction);
      if (!operation || !operation->getType()->isIntegerTy(64) ||
          (operation->getOpcode() != Instruction::And &&
           operation->getOpcode() != Instruction::Or)) continue;
      const auto *mask = dyn_cast<ConstantInt>(operation->getOperand(1));
      const Value *value = operation->getOperand(0);
      if (!mask) {
        mask = dyn_cast<ConstantInt>(operation->getOperand(0));
        value = operation->getOperand(1);
      }
      if (!mask) continue;
      uint64_t bits = mask->getZExtValue();
      bool clear = operation->getOpcode() == Instruction::And && (bits >> 63);
      if (clear) bits = ~bits;
      if (!bits || bits > 4095 || (bits & (bits + 1))) continue;
      const Value *pointer = pointerOrigin(value);
      bool pointerUse = false;
      for (const User *user : instruction.users())
        pointerUse |= isa<IntToPtrInst>(user);
      StringRef origin = pointer ? "pointer_ssa" :
          isa<LoadInst>(value) ? "word_from_memory" :
          isa<PHINode>(value) ? "merged_word" :
          isa<CallBase>(value) ? "call_word" : "scalar_or_unresolved";
      Align alignment = pointer ? getKnownAlignment(
          const_cast<Value *>(pointer), module->getDataLayout(), &instruction)
                                : Align(1);
      outs() << function.getName() << '\t'
             << (clear ? "clear" : operation->getOpcode() == Instruction::Or
                                      ? "set" : "extract")
             << '\t' << bits << '\t'
             << (instruction.getDebugLoc() ? instruction.getDebugLoc().getLine() : 0)
             << '\t' << origin << '\t' << alignment.value() << '\t'
             << pointerUse << '\n';
    }
  }
}
