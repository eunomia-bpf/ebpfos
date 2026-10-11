// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/CFG.h"

namespace asm_lifter {
// A result may be absent on an asm-goto successor. Ignore it only if the
// source caller cannot observe this dynamic result there, including PHI edges.
inline bool resultObservedFrom(CallBrInst &source,BasicBlock *destination) {
  SmallVector<BasicBlock *> pending{destination};SmallPtrSet<BasicBlock *,32> reachable;
  while (!pending.empty()) {
    auto *block=pending.pop_back_val();
    if (block==source.getParent() || !reachable.insert(block).second) continue;
    for (auto *next:successors(block)) pending.push_back(next);
  }
  for (Use &use:source.uses()) {
    auto *instruction=dyn_cast<Instruction>(use.getUser());if (!instruction) return true;
    if (isa<DbgInfoIntrinsic>(instruction)) continue;
    auto *phi=dyn_cast<PHINode>(instruction);
    if (phi && phi->getParent()==destination &&
        phi->getIncomingBlock(use.getOperandNo())==source.getParent()) return true;
    if (reachable.contains(phi?phi->getIncomingBlock(use.getOperandNo()):instruction->getParent())) return true;
  }
  return false;
}
} // namespace asm_lifter
