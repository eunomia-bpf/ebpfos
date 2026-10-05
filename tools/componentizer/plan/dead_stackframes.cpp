// SPDX-License-Identifier: GPL-2.0-only
// Drop stack save/restore pairs after inlining removes all dynamic allocas.
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

namespace {
struct DeadStackFrames : PassInfoMixin<DeadStackFrames> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      bool staticFrame = true;
      for (Instruction &instruction : instructions(function))
        if (auto *alloca = dyn_cast<AllocaInst>(&instruction))
          staticFrame &= alloca->isStaticAlloca();
      if (!staticFrame) continue;

      SmallVector<CallInst *, 4> saves;
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallInst>(&instruction);
        if (!call || call->getIntrinsicID() != Intrinsic::stacksave) continue;
        bool onlyRestored = true;
        for (User *user : call->users()) {
          auto *restore = dyn_cast<CallInst>(user);
          onlyRestored &= restore &&
                          restore->getIntrinsicID() == Intrinsic::stackrestore &&
                          restore->arg_size() == 1 &&
                          restore->getArgOperand(0) == call;
        }
        if (onlyRestored) saves.push_back(call);
      }
      for (CallInst *save : saves) {
        SmallVector<CallInst *, 4> restores;
        for (User *user : save->users())
          restores.push_back(cast<CallInst>(user));
        errs() << "V_STATIC_STACK_REMOVED\t" << function.getName() << '\t'
               << 1 << '\t' << restores.size() << '\n';
        for (CallInst *restore : restores) restore->eraseFromParent();
        save->eraseFromParent();
        changed = true;
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "p-dead-stackframes", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "p-dead-stackframes" &&
                      name != "ebpfos-static-stack-save") return false;
                  manager.addPass(DeadStackFrames());
                  return true;
                });
          }};
}
