// SPDX-License-Identifier: GPL-2.0-only
// A diagnostic pipeline entry for the production LLVM MC instruction lifter.
#include "../../tools/componentizer/plan/asm_lifter.h"
#include "../../tools/componentizer/plan/mc_bit_update.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
struct ClosureAsm : PassInfoMixin<ClosureAsm> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<CallBase *, 8> sites;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallBase>(&instruction))
          if (call->isInlineAsm()) sites.push_back(call);
    SmallPtrSet<const Instruction *, 16> privateAccesses;
    for (CallBase *call : sites) {
      auto *assembly = cast<InlineAsm>(call->getCalledOperand());
      if (!asm_lifter::liftMemoryBitUpdate(call, assembly, &privateAccesses) &&
          !asm_lifter::lift(call, assembly))
        report_fatal_error("unsupported closure instruction; original asm retained");
    }
    errs() << "CLOSURE_ASM lifted=" << sites.size() << '\n';
    return sites.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "closure-asm", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "v-closure-asm") return false;
        manager.addPass(ClosureAsm()); return true;
      });
    }};
}
