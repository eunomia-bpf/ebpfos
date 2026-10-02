// SPDX-License-Identifier: GPL-2.0-only
// List IR calls above the five-register BPF call limit without changing IR.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

int main(int argc, char **argv)
{
  if (argc != 3)
    return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) {
    error.print(argv[0], errs());
    return 3;
  }
  for (const Function &function : *module) {
    for (const BasicBlock &block : function) {
      for (const Instruction &instruction : block) {
        const auto *call = dyn_cast<CallBase>(&instruction);
        if (!call || call->arg_size() <= 5)
          continue;
        const Function *callee = call->getCalledFunction();
        if (callee && callee->isIntrinsic())
          continue;
        const Value *target = call->getCalledOperand()->stripPointerCasts();
        StringRef kind = isa<InlineAsm>(target) ? "inline_asm" :
                         callee ? "direct" :
                         isa<LoadInst>(target) ? "loaded_indirect" : "indirect";
        const DebugLoc &debug = instruction.getDebugLoc();
        StringRef file = debug ? debug->getFilename() : "-";
        unsigned line = debug ? debug.getLine() : 0;
        outs() << argv[2] << '\t' << function.getName() << '\t' << kind
               << '\t' << (callee ? callee->getName() : StringRef("-"))
               << '\t' << call->arg_size() << '\t' << file << ':' << line << '\n';
      }
    }
  }
  return 0;
}
