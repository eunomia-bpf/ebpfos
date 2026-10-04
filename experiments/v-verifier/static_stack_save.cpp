// SPDX-License-Identifier: GPL-2.0
// Remove stack-pointer snapshots whose function has no dynamic stack storage.
// LLVM's BPF backend materializes these intrinsics with pseudo register R11,
// which is not a valid instruction register in a loaded BPF program.
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

namespace {
struct StaticStackSave : PassInfoMixin<StaticStackSave> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      SmallVector<IntrinsicInst *, 8> saves;
      SmallVector<IntrinsicInst *, 8> restores;
      bool dynamicStack = false;
      for (BasicBlock &block : function)
        for (Instruction &instruction : block) {
          if (auto *alloca = dyn_cast<AllocaInst>(&instruction))
            dynamicStack |= !alloca->isStaticAlloca();
          if (auto *intrinsic = dyn_cast<IntrinsicInst>(&instruction)) {
            if (intrinsic->getIntrinsicID() == Intrinsic::stacksave)
              saves.push_back(intrinsic);
            else if (intrinsic->getIntrinsicID() == Intrinsic::stackrestore)
              restores.push_back(intrinsic);
          }
        }
      if (dynamicStack || saves.empty()) continue;

      // Only a snapshot consumed by its matching restores is removable.
      // Unknown uses and restores supplied by another value retain the
      // original LLVM semantics and remain visible to the backend.
      bool matched = true;
      for (IntrinsicInst *restore : restores)
        matched &= is_contained(saves, restore->getArgOperand(0));
      for (IntrinsicInst *save : saves)
        for (User *user : save->users())
          matched &= is_contained(restores, user);
      if (!matched) continue;
      errs() << "V_STATIC_STACK_REMOVED\t" << function.getName() << '\t'
             << saves.size() << '\t' << restores.size() << '\n';
      for (IntrinsicInst *restore : restores) restore->eraseFromParent();
      for (IntrinsicInst *save : saves) save->eraseFromParent();
      changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-static-stack-save", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-static-stack-save") return false;
                  manager.addPass(StaticStackSave());
                  return true;
                });
          }};
}
