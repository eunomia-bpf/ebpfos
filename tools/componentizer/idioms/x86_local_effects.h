// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"

namespace x86_effects {
// MC supplies an exact-width memory XADD without LOCK. Its old word
// and update come from one machine instruction, not a racing reload or a
// stronger remote atomic operation. A missing image descriptor stays unbound.
inline llvm::Value *emitLocalAdd(llvm::IRBuilder<> &builder,
    llvm::Value *memory, llvm::Value *delta) {
  unsigned bits = delta->getType()->isIntegerTy() ?
      delta->getType()->getIntegerBitWidth() : 0;
  if ((bits != 32 && bits != 64) || !memory->getType()->isPointerTy() ||
      memory->getType()->getPointerAddressSpace()) return nullptr;
  auto &module = *builder.GetInsertBlock()->getModule();
  unsigned id = koperation_data::descriptorId(module,
      bits == 32 ? "local_add32" : "local_add64");
  return id ? koperation_data::emitKoperation(builder, id, id,
      {memory, delta}, bits, true, bits / 8, true) : nullptr;
}

// Unlocked CMPXCHG also needs one locally indivisible memory instruction.
// In particular, neither a load/conditional store nor LOCK preserves it.
inline llvm::Value *emitLocalCompare(llvm::IRBuilder<> &builder,
    llvm::Value *memory, llvm::Value *expected, llvm::Value *desired) {
  unsigned bits = expected->getType()->isIntegerTy() ?
      expected->getType()->getIntegerBitWidth() : 0;
  if ((bits != 32 && bits != 64) || desired->getType() != expected->getType() ||
      !memory->getType()->isPointerTy() ||
      memory->getType()->getPointerAddressSpace()) return nullptr;
  auto &module = *builder.GetInsertBlock()->getModule();
  unsigned id = koperation_data::descriptorId(module,
      bits == 32 ? "local_cmpxchg32" : "local_cmpxchg64");
  return id ? koperation_data::emitKoperation(builder, id, id,
      {memory, desired, expected}, bits, true, bits / 8, true) : nullptr;
}
} // namespace x86_effects
