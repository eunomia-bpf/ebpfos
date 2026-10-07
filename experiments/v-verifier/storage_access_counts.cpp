// SPDX-License-Identifier: GPL-2.0-only
// Read-only observation inventory, never pointer authority or a lowering.
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 2) { errs() << "usage: storage-access-counts INPUT.bc\n"; return 1; }
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  outs() << "function\ti8_loads\ti8_stores\tvolatile_i8_loads\tvolatile_pointer_loads"
            "\tvolatile_i32_stores\tvolatile_pointer_stores\n";
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    unsigned loads = 0, stores = 0, bytes = 0, pointers = 0, words = 0, links = 0;
    for (Instruction &instruction : instructions(function)) {
      if (auto *load = dyn_cast<LoadInst>(&instruction)) {
        loads += load->getType()->isIntegerTy(8);
        bytes += load->isVolatile() && load->getType()->isIntegerTy(8);
        pointers += load->isVolatile() && load->getType()->isPointerTy();
      }
      if (auto *store = dyn_cast<StoreInst>(&instruction)) {
        Type *type = store->getValueOperand()->getType();
        stores += type->isIntegerTy(8);
        words += store->isVolatile() && type->isIntegerTy(32);
        links += store->isVolatile() && type->isPointerTy();
      }
    }
    outs() << function.getName() << '\t' << loads << '\t' << stores << '\t'
           << bytes << '\t' << pointers << '\t' << words << '\t' << links << '\n';
  }
}
