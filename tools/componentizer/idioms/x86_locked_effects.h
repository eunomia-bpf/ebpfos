// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/IR/IRBuilder.h"

namespace x86_effects {
struct LockedResult {
  llvm::Value *oldValue;
  llvm::Value *newValue;
};

// The MC lifter supplies a validated, naturally aligned 32/64-bit LOCK
// memory operation and its exact-width operand. Keep the source access as
// one atomic effect. In particular, flags describe that operation's result,
// never a second load that could observe another CPU's update.
inline LockedResult emitLockedArithmetic(llvm::IRBuilder<> &builder,
    llvm::AtomicRMWInst::BinOp operation, llvm::Value *memory,
    llvm::Value *operand, llvm::Align alignment) {
  auto *old = builder.CreateAtomicRMW(operation, memory, operand, alignment,
      llvm::AtomicOrdering::SequentiallyConsistent);
  old->setVolatile(true);
  llvm::Value *updated = nullptr;
  switch (operation) {
  case llvm::AtomicRMWInst::Add:
    updated = builder.CreateAdd(old, operand); break;
  case llvm::AtomicRMWInst::Sub:
    updated = builder.CreateSub(old, operand); break;
  case llvm::AtomicRMWInst::And:
    updated = builder.CreateAnd(old, operand); break;
  case llvm::AtomicRMWInst::Or:
    updated = builder.CreateOr(old, operand); break;
  case llvm::AtomicRMWInst::Xor:
    updated = builder.CreateXor(old, operand); break;
  default:
    llvm_unreachable("MC locked arithmetic must supply an arithmetic opcode");
  }
  // No nsw/nuw: x86 computes flags from the wrapping, exact-width result.
  return {old, updated};
}

inline llvm::Value *arithmeticFlag(llvm::IRBuilder<> &builder,
    llvm::Value *updated, bool sign) {
  auto *zero = llvm::ConstantInt::get(updated->getType(), 0);
  return sign ? builder.CreateICmpSLT(updated, zero) :
                builder.CreateICmpEQ(updated, zero);
}
} // namespace x86_effects
