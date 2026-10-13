// SPDX-License-Identifier: GPL-2.0-only
// Test adapter: C entry declarations must call an optimized LLVM definition
// with its actual convention. Linux LTO can prune its original C interface.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  llvm::LLVMContext context; llvm::SMDiagnostic diagnostic;
  auto module = llvm::parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], llvm::errs()); return 3; }
  unsigned changed = 0;
  for (llvm::Function &function : *module)
    for (llvm::Instruction &instruction : llvm::instructions(function))
      if (auto *call = llvm::dyn_cast<llvm::CallBase>(&instruction)) {
        auto *callee = call->getCalledFunction();
        if (!callee || callee->isDeclaration() ||
            call->getCallingConv() == callee->getCallingConv()) continue;
        if (call->getFunctionType() != callee->getFunctionType() ||
            call->isMustTailCall()) return 4;
        call->setCallingConv(callee->getCallingConv()); ++changed;
      }
  if (llvm::verifyModule(*module, &llvm::errs())) return 5;
  std::error_code error;
  llvm::raw_fd_ostream output(argv[2], error, llvm::sys::fs::OF_None);
  if (error) return 6;
  llvm::WriteBitcodeToFile(*module, output);
  llvm::outs() << "fixture_call_conventions=" << changed << '\n';
}
