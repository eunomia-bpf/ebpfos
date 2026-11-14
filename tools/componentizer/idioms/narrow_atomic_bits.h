// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"
#include "llvm/IR/IRBuilder.h"

namespace x86_effects {
// BPF has no byte/halfword atomic opcode. An unused old value permits the
// existing exact-width LOCK AND/OR/XOR instruction. Do not widen the access,
// emulate a retry, or replace an observed old value with a second load.
inline unsigned lowerNarrowAtomicBits(llvm::Module &module) {
  using namespace llvm;
  SmallVector<AtomicRMWInst *, 16> sites;
  for (auto &function : module) for (auto &block : function)
    for (auto &instruction : block)
      if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction)) sites.push_back(atomic);
  unsigned changed = 0;
  for (auto *atomic : sites) {
    auto *value = atomic->getValOperand();
    unsigned bits = value->getType()->isIntegerTy() ?
        value->getType()->getIntegerBitWidth() : 0;
    if ((bits != 8 && bits != 16) || !atomic->use_empty() ||
        atomic->getPointerAddressSpace() ||
        atomic->getOrdering() != AtomicOrdering::SequentiallyConsistent ||
        atomic->getSyncScopeID() != SyncScope::System) continue;
    StringRef operation;
    switch (atomic->getOperation()) {
    case AtomicRMWInst::And: operation = "and"; break;
    case AtomicRMWInst::Or: operation = "or"; break;
    case AtomicRMWInst::Xor: operation = "xor"; break;
    default: continue;
    }
    unsigned id = koperation_data::descriptorId(module,
        "locked_" + operation.str() + std::to_string(bits));
    if (!id) continue;
    IRBuilder<> builder(atomic);
    builder.SetCurrentDebugLocation(atomic->getDebugLoc());
    // The real descriptor checks exactly the source byte/halfword span and
    // its writer's authority. Its word mask ABI changes no memory width.
    koperation_data::emitKoperation(builder, id, id,
        {atomic->getPointerOperand(), builder.CreateZExt(value, builder.getInt32Ty())},
        32, true, bits / 8, true);
    atomic->eraseFromParent();
    ++changed;
  }
  errs() << "U_NARROW_ATOMIC_BITS sites=" << changed << '\n';
  return changed;
}
}
