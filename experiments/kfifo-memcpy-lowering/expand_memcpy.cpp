// SPDX-License-Identifier: MIT
// Experiment-only generic LLVM pass for dynamic llvm.memcpy intrinsics.
#include "llvm/IR/BasicBlock.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include <vector>

using namespace llvm;

namespace {
class ExpandDynamicMemcpy : public PassInfoMixin<ExpandDynamicMemcpy> {
  bool Decrement;

public:
  explicit ExpandDynamicMemcpy(bool Decrement = false) : Decrement(Decrement) {}

  PreservedAnalyses run(Function &F, FunctionAnalysisManager &) {
    std::vector<MemCpyInst *> Calls;
    for (BasicBlock &BB : F)
      for (Instruction &I : BB)
        if (auto *Copy = dyn_cast<MemCpyInst>(&I))
          if (!isa<ConstantInt>(Copy->getLength()))
            Calls.push_back(Copy);

    for (MemCpyInst *Copy : Calls) {
      BasicBlock *Before = Copy->getParent();
      BasicBlock *After = Before->splitBasicBlock(Copy, "memcpy.after");
      Before->getTerminator()->eraseFromParent();
      BasicBlock *Loop = BasicBlock::Create(F.getContext(), "memcpy.loop", &F,
                                           After);
      IRBuilder<> Pre(Before);
      Value *Length = Copy->getLength();
      Value *Zero = ConstantInt::get(Length->getType(), 0);
      Pre.CreateCondBr(Pre.CreateICmpEQ(Length, Zero), After, Loop);

      IRBuilder<> Body(Loop);
      if (Decrement) {
        PHINode *Remaining = Body.CreatePHI(Length->getType(), 2,
                                             "memcpy.remaining");
        PHINode *Src = Body.CreatePHI(Copy->getSource()->getType(), 2,
                                      "memcpy.src");
        PHINode *Dst = Body.CreatePHI(Copy->getDest()->getType(), 2,
                                      "memcpy.dst");
        Remaining->addIncoming(Length, Before);
        Src->addIncoming(Copy->getSource(), Before);
        Dst->addIncoming(Copy->getDest(), Before);
        LoadInst *Byte = Body.CreateLoad(Body.getInt8Ty(), Src);
        Byte->setVolatile(Copy->isVolatile());
        StoreInst *Store = Body.CreateStore(Byte, Dst);
        Store->setVolatile(Copy->isVolatile());
        Value *Next = Body.CreateSub(Remaining,
                                     ConstantInt::get(Length->getType(), 1));
        Remaining->addIncoming(Next, Loop);
        Src->addIncoming(Body.CreateGEP(Body.getInt8Ty(), Src,
                                        Body.getInt64(1)), Loop);
        Dst->addIncoming(Body.CreateGEP(Body.getInt8Ty(), Dst,
                                        Body.getInt64(1)), Loop);
        Body.CreateCondBr(Body.CreateICmpNE(Next, Zero), Loop, After);
      } else {
        PHINode *Index = Body.CreatePHI(Length->getType(), 2, "memcpy.index");
        Index->addIncoming(Zero, Before);
        Value *Src = Body.CreateGEP(Body.getInt8Ty(), Copy->getSource(), Index);
        Value *Dst = Body.CreateGEP(Body.getInt8Ty(), Copy->getDest(), Index);
        LoadInst *Byte = Body.CreateLoad(Body.getInt8Ty(), Src);
        Byte->setVolatile(Copy->isVolatile());
        StoreInst *Store = Body.CreateStore(Byte, Dst);
        Store->setVolatile(Copy->isVolatile());
        Value *Next = Body.CreateAdd(Index,
                                     ConstantInt::get(Length->getType(), 1));
        Index->addIncoming(Next, Loop);
        Body.CreateCondBr(Body.CreateICmpULT(Next, Length), Loop, After);
      }
      Copy->eraseFromParent();
    }
    return Calls.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "expand-dynamic-memcpy", LLVM_VERSION_STRING,
          [](PassBuilder &PB) {
            PB.registerPipelineParsingCallback(
                [](StringRef Name, FunctionPassManager &FPM,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (Name == "expand-dynamic-memcpy")
                    FPM.addPass(ExpandDynamicMemcpy(false));
                  else if (Name == "expand-dynamic-memcpy-decrement")
                    FPM.addPass(ExpandDynamicMemcpy(true));
                  else
                    return false;
                  return true;
                });
          }};
}
