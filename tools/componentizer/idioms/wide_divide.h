// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/IR/IRBuilder.h"

namespace x86_effects {
// DIV64r's defined domain is d != 0 and high < d. For a constant word
// divisor, divide the two low-word limbs in radix 2^32. Each remainder is
// below d <= 2^32-1, so the next partial dividend fits one BPF i64 word.
// This retains quotient and remainder without a bit-at-a-time loop. It has
// the same defined-domain requirement as the general DIV instruction lift;
// it supplies no pointer, range or nonnull fact to a caller.
inline llvm::Value *divideWideByWord(llvm::IRBuilder<> &builder,
    llvm::Value *divisor, llvm::Value *low, llvm::Value *high,
    llvm::StructType *resultType) {
  auto *constant = llvm::dyn_cast<llvm::ConstantInt>(divisor);
  if (!constant || constant->isZero() ||
      constant->getValue().getActiveBits() > 32) return nullptr;
  // One coherent value for repeated limbs of an undef input.
  low = builder.CreateFreeze(low);
  high = builder.CreateFreeze(high);
  auto *mask = builder.getInt64(0xffffffffULL);
  auto *remainder = builder.CreateURem(high, divisor);
  auto *upper = builder.CreateOr(builder.CreateShl(remainder, 32),
                                builder.CreateLShr(low, 32));
  auto *upperQuotient = builder.CreateUDiv(upper, divisor);
  remainder = builder.CreateURem(upper, divisor);
  auto *lower = builder.CreateOr(builder.CreateShl(remainder, 32),
                                builder.CreateAnd(low, mask));
  auto *quotient = builder.CreateOr(builder.CreateShl(upperQuotient, 32),
                                   builder.CreateUDiv(lower, divisor));
  remainder = builder.CreateURem(lower, divisor);
  auto *result = builder.CreateInsertValue(
      llvm::PoisonValue::get(resultType), quotient, 0);
  return builder.CreateInsertValue(result, remainder, 1);
}
} // namespace x86_effects
