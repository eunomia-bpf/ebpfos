// SPDX-License-Identifier: GPL-2.0-only
// Native-only test fixture adaptation through LLVM APIs.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;

static bool cpuHelper(CallBase &call) {
  auto *pointer = dyn_cast<ConstantExpr>(call.getCalledOperand());
  auto *number = pointer && pointer->getOpcode() == Instruction::IntToPtr ?
      dyn_cast<ConstantInt>(pointer->getOperand(0)) : nullptr;
  return number && number->equalsInt(154);
}

int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[2], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  StringRef mode(argv[1]);
  const char *positive[] = {"read8", "read16", "read32", "read64", "read_offset",
      "address8", "address16", "address32", "address64", "address_field"};
  for (const char *name : positive) {
    auto *function = module->getFunction(name);
    if (!function) return 3;
    if (mode == "original") { function->setName(Twine("original_") + name); continue; }
    bool helper = false;
    for (Instruction &inst : instructions(*function))
      if (auto *call = dyn_cast<CallBase>(&inst)) {
        if (isa<InlineAsm>(call->getCalledOperand())) return 4;
        helper |= cpuHelper(*call);
      }
    if (!helper) return 5;
  }
  if (mode != "original") {
    for (const char *name : {"unknown", "other_segment", "address_ordinary", "address_adjusted"}) {
      auto *function = module->getFunction(name);
      if (!function) return 6;
      bool assembly = false;
      for (Instruction &inst : instructions(*function))
        if (auto *call = dyn_cast<CallBase>(&inst))
          assembly |= isa<InlineAsm>(call->getCalledOperand());
      if (!assembly) return 7;
      function->eraseFromParent();
    }
    if (mode == "native") {
      auto *pointer = PointerType::getUnqual(context);
      auto mock = module->getOrInsertFunction("test_this_cpu_ptr",
          FunctionType::get(pointer, {pointer}, false));
      for (const char *name : positive) {
        auto *function = module->getFunction(name);
        for (Instruction &inst : instructions(*function))
          if (auto *call = dyn_cast<CallBase>(&inst); call && cpuHelper(*call))
            call->setCalledFunction(mock);
        function->setName(Twine("lifted_") + name);
      }
    } else if (mode != "positive") return 8;
  }
  std::error_code error;
  raw_fd_ostream out(argv[3], error, sys::fs::OF_None);
  if (error) return 9;
  WriteBitcodeToFile(*module, out);
}
