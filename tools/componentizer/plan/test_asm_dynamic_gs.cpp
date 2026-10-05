// SPDX-License-Identifier: GPL-2.0-only
// Inspect the actual lowering and replace helper 154 only for native tests.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 3 && argc != 5) return 2;
  unsigned expectedHelpers = argc == 5 ? std::stoul(argv[3]) : 6;
  unsigned expectedStores = argc == 5 ? std::stoul(argv[4]) : 6;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  unsigned helpers = 0, stores = 0;
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function)) {
      if (auto *store = dyn_cast<StoreInst>(&instruction)) {
        if (!store->isVolatile() || store->getAlign() != Align(1)) return 3;
        ++stores;
      }
      auto *call = dyn_cast<CallBase>(&instruction);
      if (!call) continue;
      if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
        if (!assembly->getAsmString().empty()) return 4;
        continue;
      }
      auto *target = dyn_cast<ConstantExpr>(call->getCalledOperand());
      if (!target || target->getOpcode() != Instruction::IntToPtr) continue;
      auto *number = dyn_cast<ConstantInt>(target->getOperand(0));
      if (!number || !number->equalsInt(154) || call->arg_size() != 1) return 5;
      // Fixture inputs are arguments/GEPs or named per-CPU globals.
      Value *base = call->getArgOperand(0);
      while (auto *gep = dyn_cast<GetElementPtrInst>(base))
        base = gep->getPointerOperand();
      auto *global = dyn_cast<GlobalVariable>(base);
      if (!isa<Argument>(base) &&
          !(global && global->getMetadata("ebpfos.percpu_ksym") &&
            global->getSection() == ".ksyms")) return 6;
      call->setCalledFunction(module->getOrInsertFunction(
          "test_this_cpu_ptr", call->getFunctionType()));
      ++helpers;
    }
  if (helpers != expectedHelpers || stores != expectedStores ||
      verifyModule(*module, &errs())) return 7;
  std::error_code failure;
  raw_fd_ostream output(argv[2], failure, sys::fs::OF_None);
  if (failure) return 8;
  WriteBitcodeToFile(*module, output);
  outs() << helpers << " GS inputs / " << stores
         << " volatile stores checked\n";
}
