// SPDX-License-Identifier: GPL-2.0
/* Expand LLVM zero counts to integer operations for the BPF v3 backend. */
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "../idioms/bitmap_scan_bounds.h"
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"

using namespace llvm;

namespace {
struct LowerCttz : PassInfoMixin<LowerCttz> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned bounded=0;
    for (Function &function:module)
      if (!function.isDeclaration())bounded+=ebpfos::boundBitmapScans(function);
    SmallVector<IntrinsicInst *, 16> calls;
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : block)
          if (auto *intrinsic = dyn_cast<IntrinsicInst>(&instruction))
            if ((intrinsic->getIntrinsicID() == Intrinsic::cttz ||
                 intrinsic->getIntrinsicID() == Intrinsic::ctlz) &&
                (intrinsic->getType()->isIntegerTy(32) ||
                 intrinsic->getType()->isIntegerTy(64)))
              calls.push_back(intrinsic);

    unsigned leading = 0;
    for (IntrinsicInst *call : calls) {
      IRBuilder<> builder(call);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *type = cast<IntegerType>(call->getType());
      unsigned width = type->getBitWidth();
      Value *input = call->getArgOperand(0);
      if (auto *constant = dyn_cast<ConstantInt>(input)) {
        unsigned count = call->getIntrinsicID() == Intrinsic::cttz ?
            constant->getValue().countTrailingZeros() : constant->getValue().countLeadingZeros();
        call->replaceAllUsesWith(ConstantInt::get(type, count));
        call->eraseFromParent();
        continue;
      }
      // Use the existing generic instruction/proof binding when this image
      // supplies it. Missing descriptors retain the ordinary integer lowering.
      unsigned tzcnt = koperation_data::descriptorId(module, "tzcnt64");
      if (call->getIntrinsicID() == Intrinsic::cttz && width == 64 && tzcnt) {
        // Both the registered proof and TZCNTQ RDI,RAX leave R1 intact.
        // Keep that input live; R0 and all scratch clobbers stay unchanged.
        // The original LLVM intrinsic is pure. Carry that source property
        // rather than introducing a memory/side-effect barrier around it.
        Value *count = koperation_data::emitSourceMemoryFreeKoperation(
            builder, tzcnt, tzcnt, {builder.CreateFreeze(input)}, 64, true, true, true);
        // TZCNT64 returns 0 through 64. Before replacing the intrinsic
        // with an opaque operation, make wide AND masks fit the signed
        // immediate field while preserving all seven possible result bits.
        for (User *user : call->users()) {
          auto *mask = dyn_cast<BinaryOperator>(user);
          if (!mask || mask->getOpcode() != Instruction::And) continue;
          auto *bits = dyn_cast<ConstantInt>(mask->getOperand(1));
          if (!bits || bits->getValue().isSignedIntN(32)) continue;
          mask->setOperand(1, ConstantInt::get(type, bits->getValue().trunc(7).sext(64)));
        }
        call->replaceAllUsesWith(count);
        call->eraseFromParent();
        continue;
      }
      Value *word = input;
      Value *count = ConstantInt::get(type, 0);
      bool high = call->getIntrinsicID() == Intrinsic::ctlz;
      leading += high;
      for (unsigned step = width / 2; step; step /= 2) {
        Value *part = high ? builder.CreateLShr(word, width - step) :
            builder.CreateAnd(word,
                ConstantInt::get(type, APInt::getLowBitsSet(width, step)));
        Value *empty = builder.CreateICmpEQ(part, ConstantInt::get(type, 0));
        word = builder.CreateSelect(
            empty, high ? builder.CreateShl(word, step) :
                          builder.CreateLShr(word, step), word);
        count = builder.CreateSelect(
            empty, builder.CreateAdd(count, ConstantInt::get(type, step)), count);
      }
      // Returning the width on zero also refines either zero-undef form.
      count = builder.CreateSelect(
          builder.CreateICmpEQ(input, ConstantInt::get(type, 0)),
          ConstantInt::get(type, width), count);
      call->replaceAllUsesWith(count);
      call->eraseFromParent();
    }
    errs() << "CTTZ_LOWERING lowered=" << calls.size() - leading
           << " ctlz=" << leading << '\n';
    return calls.empty() && !bounded ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-lower-cttz", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            // O2's loop-idiom recognition can introduce zero counts from a bitmap
            // scan after the explicit early lowering. BPF v3 cannot select
            // that node. Lower again at the end of the optimizer pipeline;
            // no bound, memory access, ordering or pointer contract changes.
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &manager, OptimizationLevel) {
                  manager.addPass(LowerCttz());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-lower-cttz") return false;
                  manager.addPass(LowerCttz());
                  return true;
                });
          }};
}
