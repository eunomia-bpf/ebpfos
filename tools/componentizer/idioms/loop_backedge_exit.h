// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include <optional>

namespace ebpfos {
struct LoopBackedgeExit {
  llvm::BranchInst *backedge;
  llvm::BasicBlock *exiting;
  llvm::BasicBlock *outside;
  llvm::SmallVector<std::pair<llvm::PHINode *,llvm::Value *>,4> values;
};
// A proved finite loop can test its exit before the body and use an
// unconditional latch. Its source exit values must also be available at the
// latch, where the redundant finite-state exhaustion edge is introduced.
inline std::optional<LoopBackedgeExit> loopBackedgeExit(
    llvm::Loop &loop, llvm::DominatorTree &dominance) {
  using namespace llvm;
  auto *latch=loop.getLoopLatch();
  auto *edge=latch ? dyn_cast<BranchInst>(latch->getTerminator()) : nullptr;
  if(!edge)return std::nullopt;
  if(edge->isConditional()) {
    unsigned continuation=edge->getSuccessor(0)==loop.getHeader()?0:1;
    if(edge->getSuccessor(continuation)!=loop.getHeader() ||
        loop.contains(edge->getSuccessor(1-continuation)))return std::nullopt;
    LoopBackedgeExit result{edge,latch,edge->getSuccessor(1-continuation),{}};
    for(PHINode &phi:result.outside->phis())
      result.values.emplace_back(&phi,phi.getIncomingValueForBlock(latch));
    return result;
  }
  if(edge->getSuccessor(0)!=loop.getHeader())return std::nullopt;
  SmallVector<BasicBlock *,8> exits;loop.getExitingBlocks(exits);
  for(BasicBlock *from:exits) {
    auto *test=from->getTerminator();
    if((!isa<BranchInst>(test) && !isa<SwitchInst>(test)) ||
        !dominance.dominates(from,latch))continue;
    // A switch has the same source exit obligation as a conditional branch.
    // Retain its original destinations and conditions. Only the redundant,
    // source-proved exhaustion edge uses an available original exit value.
    for(BasicBlock *outside:successors(from)) {
      if(loop.contains(outside))continue;
      bool available=true;LoopBackedgeExit result{edge,from,outside,{}};
      for(PHINode &phi:outside->phis()) {
        Value *incoming=phi.getIncomingValueForBlock(from);
        result.values.emplace_back(&phi,incoming);
        if(auto *value=dyn_cast<Instruction>(incoming))
          available&=dominance.dominates(value,edge);
      }
      if(available)return result;
    }
  }
  return std::nullopt;
}
} // namespace ebpfos
