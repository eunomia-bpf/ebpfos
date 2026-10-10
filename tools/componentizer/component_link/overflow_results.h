// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/TargetParser/Triple.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/raw_ostream.h"

namespace component_link {
// LLVM's BPF backend expands 64-bit checked multiplication into a wide
// libcall after IR passes have run. Keep both intrinsic results explicit in
// ordinary scalar IR instead; neither a call ABI nor wide arithmetic is needed.
inline bool lowerMultiplyOverflow(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF()) return false;
  SmallVector<IntrinsicInst *, 16> calls;
  for (Function &function : module)
    for (Instruction &instruction : instructions(function)) {
      auto *call = dyn_cast<IntrinsicInst>(&instruction);
      if (!call || (call->getIntrinsicID() != Intrinsic::smul_with_overflow &&
                    call->getIntrinsicID() != Intrinsic::umul_with_overflow)) continue;
      auto *type = dyn_cast<IntegerType>(call->getArgOperand(0)->getType());
      if (type && type->getBitWidth() <= 64) calls.push_back(call);
    }
  for (IntrinsicInst *call : calls) {
    IRBuilder<> builder(call);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    Value *a = builder.CreateFreeze(call->getArgOperand(0));
    Value *b = builder.CreateFreeze(call->getArgOperand(1));
    unsigned width = a->getType()->getIntegerBitWidth();
    bool signedProduct = call->getIntrinsicID() == Intrinsic::smul_with_overflow;
    Value *low = builder.CreateMul(a, b);
    Value *overflow;
    if (width <= 32) {
      Value *wideA = signedProduct ? builder.CreateSExt(a, builder.getInt64Ty())
                                  : builder.CreateZExt(a, builder.getInt64Ty());
      Value *wideB = signedProduct ? builder.CreateSExt(b, builder.getInt64Ty())
                                  : builder.CreateZExt(b, builder.getInt64Ty());
      Value *product = builder.CreateMul(wideA, wideB);
      Value *retained = signedProduct ? builder.CreateSExt(low, builder.getInt64Ty())
                                     : builder.CreateZExt(low, builder.getInt64Ty());
      overflow = builder.CreateICmpNE(product, retained);
    } else {
      // Magnitudes fit in an unsigned word even for the signed minimum.
      // All operations are modular and carry no nsw/nuw promises.
      Value *negative = nullptr;
      if (signedProduct) {
        Value *aNegative = builder.CreateICmpSLT(a, ConstantInt::get(a->getType(), 0));
        Value *bNegative = builder.CreateICmpSLT(b, ConstantInt::get(b->getType(), 0));
        negative = builder.CreateXor(aNegative, bNegative);
        a = builder.CreateSelect(aNegative, builder.CreateNeg(a), a);
        b = builder.CreateSelect(bNegative, builder.CreateNeg(b), b);
      }
      a = builder.CreateZExtOrTrunc(a, builder.getInt64Ty());
      b = builder.CreateZExtOrTrunc(b, builder.getInt64Ty());
      Value *mask = builder.getInt64(0xffffffffULL);
      Value *a0 = builder.CreateAnd(a, mask), *a1 = builder.CreateLShr(a, 32);
      Value *b0 = builder.CreateAnd(b, mask), *b1 = builder.CreateLShr(b, 32);
      Value *p00 = builder.CreateMul(a0, b0), *p01 = builder.CreateMul(a0, b1);
      Value *p10 = builder.CreateMul(a1, b0), *p11 = builder.CreateMul(a1, b1);
      Value *middle = builder.CreateAdd(builder.CreateLShr(p00, 32),
          builder.CreateAdd(builder.CreateAnd(p01, mask), builder.CreateAnd(p10, mask)));
      Value *high = builder.CreateAdd(p11,
          builder.CreateAdd(builder.CreateLShr(p01, 32),
          builder.CreateAdd(builder.CreateLShr(p10, 32), builder.CreateLShr(middle, 32))));
      Value *limit = ConstantInt::get(builder.getInt64Ty(), APInt::getLowBitsSet(64, width));
      if (signedProduct) {
        Value *positiveLimit = ConstantInt::get(builder.getInt64Ty(),
                                               APInt::getLowBitsSet(64, width - 1));
        Value *negativeLimit = ConstantInt::get(builder.getInt64Ty(),
                                               APInt::getOneBitSet(64, width - 1));
        limit = builder.CreateSelect(negative, negativeLimit, positiveLimit);
      }
      overflow = builder.CreateOr(builder.CreateICmpNE(high, builder.getInt64(0)),
          builder.CreateICmpUGT(builder.CreateMul(a, b), limit));
    }
    Value *result = builder.CreateInsertValue(PoisonValue::get(call->getType()), low, 0);
    result = builder.CreateInsertValue(result, overflow, 1);
    call->replaceAllUsesWith(result);
    errs() << "MULTIPLY_OVERFLOW_LOWER " << call->getFunction()->getName()
           << ' ' << (signedProduct ? "signed" : "unsigned") << width << '\n';
    call->eraseFromParent();
  }
  return !calls.empty();
}
} // namespace component_link
