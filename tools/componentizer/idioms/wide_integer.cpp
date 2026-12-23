// SPDX-License-Identifier: GPL-2.0-only
// BPF has word arithmetic, but no 128-bit multiply or dynamic wide shift.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/TargetParser/Triple.h"
using namespace llvm;
namespace {
struct WideIntegers : PassInfoMixin<WideIntegers> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (!Triple(module.getTargetTriple()).isBPF()) return PreservedAnalyses::all();
    unsigned products = 0, shifts = 0, functions = 0;
    for (Function &function : module) {
      SmallVector<BinaryOperator *, 8> work;
      SmallVector<BinaryOperator *, 8> shiftWork;
      for (Instruction &instruction : instructions(function))
        if (auto *operation = dyn_cast<BinaryOperator>(&instruction))
          if (operation->getType()->isIntegerTy(128)) {
            if (operation->getOpcode() == Instruction::Mul) work.push_back(operation);
            else if (operation->isShift() && !isa<ConstantInt>(operation->getOperand(1)))
              shiftWork.push_back(operation);
          }
      functions += !work.empty() || !shiftWork.empty();
      for (auto *operation : work) {
        IRBuilder<> b(operation); b.SetCurrentDebugLocation(operation->getDebugLoc());
        // Each input is used in several limbs. Choose one value for an undef
        // input, rather than allowing the limbs to observe different choices.
        auto stable = [&](Value *value) -> Value * {
          // Freezing the source word also keeps its extension's upper bits
          // known zero. For poison this chooses an allowed frozen value.
          if (auto *extension = dyn_cast<ZExtInst>(value))
            return b.CreateZExt(b.CreateFreeze(extension->getOperand(0)), value->getType());
          return b.CreateFreeze(value);
        };
        Value *a = stable(operation->getOperand(0));
        Value *c = stable(operation->getOperand(1));
        Value *al = b.CreateTrunc(a, b.getInt64Ty());
        Value *cl = b.CreateTrunc(c, b.getInt64Ty());
        unsigned az = computeKnownBits(a, module.getDataLayout()).countMinLeadingZeros();
        unsigned cz = computeKnownBits(c, module.getDataLayout()).countMinLeadingZeros();
        bool words = az >= 64 && cz >= 64;
        // For (u64 * u32) >> 32, the upper limb contributes its entire
        // product and the lower limb contributes only the carry. Both
        // partial products and their sum fit in 64 bits.
        auto *shift = operation->hasOneUse() ? dyn_cast<BinaryOperator>(*operation->user_begin()) : nullptr;
        auto *count = shift ? dyn_cast<ConstantInt>(shift->getOperand(1)) : nullptr;
        if (words && (az >= 96 || cz >= 96) && shift &&
            shift->getOpcode() == Instruction::LShr && count && count->equalsInt(32)) {
          if (cz < 96) std::swap(al, cl);
          Value *carry = b.CreateLShr(b.CreateMul(b.CreateAnd(al, b.getInt64(0xffffffff)), cl), 32);
          Value *upper = b.CreateMul(b.CreateLShr(al, 32), cl);
          shift->replaceAllUsesWith(b.CreateZExt(b.CreateAdd(upper, carry), shift->getType()));
          shift->eraseFromParent();
          operation->eraseFromParent();
          ++products;
          continue;
        }
        Value *ah = b.CreateTrunc(b.CreateLShr(a, 64), b.getInt64Ty());
        Value *ch = b.CreateTrunc(b.CreateLShr(c, 64), b.getInt64Ty());
        Value *low = b.CreateMul(al, cl);
        // A common wide product is two zero-extended words. If both words
        // fit u32, their exact product fits u64: no partial products or high
        // carry calculation is needed. Keep the general limb path for all
        // other values. This is an arithmetic identity, not a source range
        // assumption, and the frozen operands are shared by both paths.
        BasicBlock *narrow = nullptr, *wide = nullptr, *join = nullptr;
        if (words) {
          BasicBlock *before = operation->getParent();
          join = before->splitBasicBlock(operation, "product.join");
          wide = BasicBlock::Create(module.getContext(), "product.wide", &function, join);
          narrow = before;
          b.SetInsertPoint(before->getTerminator());
          Value *fits = b.CreateICmpULT(b.CreateOr(al, cl), b.getInt64(1ULL << 32));
          b.CreateCondBr(fits, join, wide);
          before->getTerminator()->eraseFromParent();
          b.SetInsertPoint(wide);
        }
        Value *mask = b.getInt64(0xffffffffULL);
        Value *a0 = b.CreateAnd(al, mask), *a1 = b.CreateLShr(al, 32);
        Value *c0 = b.CreateAnd(cl, mask), *c1 = b.CreateLShr(cl, 32);
        Value *p00 = b.CreateMul(a0, c0), *p01 = b.CreateMul(a0, c1);
        Value *p10 = b.CreateMul(a1, c0), *p11 = b.CreateMul(a1, c1);
        // The middle sum is at most 3*(2^32-1), so its carry fits two bits.
        Value *middle = b.CreateAdd(b.CreateLShr(p00, 32),
            b.CreateAdd(b.CreateAnd(p01, mask), b.CreateAnd(p10, mask)));
        Value *high = b.CreateAdd(p11,
            b.CreateAdd(b.CreateLShr(p01, 32),
            b.CreateAdd(b.CreateLShr(p10, 32), b.CreateLShr(middle, 32))));
        // Terms involving both upper words vanish modulo 2^128.
        high = b.CreateAdd(high, b.CreateAdd(b.CreateMul(ah, cl), b.CreateMul(al, ch)));
        if (join) {
          b.CreateBr(join);
          b.SetInsertPoint(&*join->begin());
          auto *selected = b.CreatePHI(b.getInt64Ty(), 2, "product.high");
          selected->addIncoming(b.getInt64(0), narrow);
          selected->addIncoming(high, wide);
          high = selected;
        }
        Value *result = b.CreateOr(b.CreateZExt(low, operation->getType()),
            b.CreateShl(b.CreateZExt(high, operation->getType()), 64));
        // Limb operations are modular. Copying nsw/nuw from the wide product
        // would incorrectly forbid legitimate carries in individual words.
        operation->replaceAllUsesWith(result); operation->eraseFromParent(); ++products;
      }
      for (auto *operation : shiftWork) {
        IRBuilder<> b(operation); b.SetCurrentDebugLocation(operation->getDebugLoc());
        Value *input = b.CreateFreeze(operation->getOperand(0));
        Value *amount = b.CreateFreeze(operation->getOperand(1));
        Value *low = b.CreateTrunc(input, b.getInt64Ty());
        Value *high = b.CreateTrunc(b.CreateLShr(input, 64), b.getInt64Ty());
        // All source counts >=128 produce poison. Masking those counts is a
        // refinement; defined counts keep their exact value. Every generated
        // word shift stays in [0,63], including the unselected alternatives.
        Value *bits = b.CreateAnd(b.CreateTrunc(amount, b.getInt64Ty()), b.getInt64(127));
        Value *wordBits = b.CreateAnd(bits, b.getInt64(63));
        Value *otherBits = b.CreateAnd(b.CreateSub(b.getInt64(64), wordBits), b.getInt64(63));
        Value *zero = b.CreateICmpEQ(wordBits, b.getInt64(0));
        Value *firstWord = b.CreateICmpULT(bits, b.getInt64(64));
        Value *lo, *hi;
        if (operation->getOpcode() == Instruction::Shl) {
          Value *carry = b.CreateSelect(zero, b.getInt64(0), b.CreateLShr(low, otherBits));
          lo = b.CreateSelect(firstWord, b.CreateShl(low, wordBits), b.getInt64(0));
          hi = b.CreateSelect(firstWord,
              b.CreateOr(b.CreateShl(high, wordBits), carry), b.CreateShl(low, wordBits));
        } else {
          bool arithmetic = operation->getOpcode() == Instruction::AShr;
          Value *upper = arithmetic ? b.CreateAShr(high, wordBits) : b.CreateLShr(high, wordBits);
          Value *carry = b.CreateSelect(zero, b.getInt64(0), b.CreateShl(high, otherBits));
          lo = b.CreateSelect(firstWord, b.CreateOr(b.CreateLShr(low, wordBits), carry), upper);
          hi = b.CreateSelect(firstWord, upper,
              arithmetic ? b.CreateAShr(high, 63) : b.getInt64(0));
        }
        Value *result = b.CreateOr(b.CreateZExt(lo, operation->getType()),
            b.CreateShl(b.CreateZExt(hi, operation->getType()), 64));
        operation->replaceAllUsesWith(result); operation->eraseFromParent(); ++shifts;
      }
    }
    outs() << formatv("{0}\n", json::Value(json::Object{
        {"wide_products", products}, {"wide_shifts", shifts}, {"functions", functions}}));
    return products || shifts ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-wide-integers", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-wide-integers") return false;
        passes.addPass(WideIntegers()); return true;
      });
    }};
}
