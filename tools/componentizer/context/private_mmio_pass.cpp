// SPDX-License-Identifier: GPL-2.0-only
/* Model x86 MMIO reads/writes as volatile accesses to a private image. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

using namespace llvm;

namespace {
struct PrivateMMIO : PassInfoMixin<PrivateMMIO> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<CallInst *> calls;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallInst>(&instruction);
        if (call && isa<InlineAsm>(call->getCalledOperand()))
          calls.push_back(call);
      }
    unsigned lowered = 0;
    for (CallInst *call : calls) {
      auto *assembly = cast<InlineAsm>(call->getCalledOperand());
      StringRef body = assembly->getAsmString();
      StringRef constraints = assembly->getConstraintString();
      IRBuilder<> builder(call);
      if ((body == "movl $1,$0" || body == "movq $1,$0") &&
          constraints.starts_with("=r,*m,")) {
        auto *load = builder.CreateLoad(call->getType(), call->getArgOperand(0));
        load->setVolatile(true);
        call->replaceAllUsesWith(load);
      } else if ((body == "movl $0,$1" || body == "movq $0,$1") &&
                 constraints.starts_with("r,*m,")) {
        builder.CreateStore(call->getArgOperand(0), call->getArgOperand(1))
            ->setVolatile(true);
      } else {
        continue;
      }
      call->eraseFromParent();
      ++lowered;
    }
    errs() << "private MMIO forms lowered=" << lowered << "\n";
    return lowered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "m3-private-mmio", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback(
            [](StringRef name, ModulePassManager &manager,
               ArrayRef<PassBuilder::PipelineElement>) {
              if (name != "m3-private-mmio") return false;
              manager.addPass(PrivateMMIO());
              return true;
            });
      }};
}
