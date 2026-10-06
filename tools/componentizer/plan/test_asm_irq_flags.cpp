// SPDX-License-Identifier: GPL-2.0-only
// Test-only substitution of the emitted PUSHF64 proof for a host IF model.
#include "koperation_result.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 3) return 1;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) return 2;
  SmallVector<CallInst *> proofs;
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      if (ebpfos::koperationFunction(instruction) == 128)
        if (auto *call = dyn_cast<CallInst>(&instruction)) proofs.push_back(call);
  if (proofs.size() != 1) return 3;
  auto query = module->getOrInsertFunction("saved_flags",
      FunctionType::get(Type::getInt64Ty(context), false));
  auto *proof = proofs.front();
  if (!proof->arg_empty() || !proof->getType()->isIntegerTy(64)) return 4;
  IRBuilder<> builder(proof);
  proof->replaceAllUsesWith(builder.CreateCall(query));
  proof->eraseFromParent();
  if (verifyModule(*module, &errs())) return 5;
  std::error_code error;
  raw_fd_ostream output(argv[2], error, sys::fs::OF_None);
  if (error) return 6;
  module->print(output, nullptr);
}
