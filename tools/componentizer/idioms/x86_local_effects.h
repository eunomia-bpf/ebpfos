// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"

namespace x86_effects {
// MC supplies an exact-width, aligned memory XADD without LOCK. Its old word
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
      {memory, delta}, bits) : nullptr;
}
} // namespace x86_effects
