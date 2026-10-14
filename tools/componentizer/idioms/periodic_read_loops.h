// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "checked_read_body.h"
#include <optional>

namespace ebpfos {
// A source read-only loop with mustprogress cannot run forever without an
// observable event. With one w-bit induction state, a nonzero modular increment
// repeats within 2^w states. Ordinary initialized reads from
// unchanged source memory are deterministic; a defined execution must leave
// before that repeated state. This is a source bound, not a verifier work cap.
inline std::optional<uint64_t> periodicReadLoopBound(llvm::Loop &loop) {
  using namespace llvm;
  Function &function = *loop.getHeader()->getParent();
  if (!hasMustProgress(&loop) || !loop.getSubLoops().empty() ||
      !function.hasFnAttribute(Attribute::NoSync))
    return std::nullopt;
  auto *latch = loop.getLoopLatch();
  auto *outside = loop.getLoopPredecessor();
  if (!latch || !outside) return std::nullopt;
  PHINode *state = nullptr;
  for (PHINode &phi : loop.getHeader()->phis()) {
    if (state || !phi.getType()->isIntegerTy() ||
        phi.getType()->getIntegerBitWidth() > 64 ||
        phi.getNumIncomingValues() != 2) return std::nullopt;
    state = &phi;
  }
  if (!state) return std::nullopt;
  auto *next = dyn_cast_or_null<BinaryOperator>(state->getIncomingValueForBlock(latch));
  if (!next || next->getOpcode() != Instruction::Add) return std::nullopt;
  ConstantInt *stride = nullptr;
  if (next->getOperand(0) == state) stride = dyn_cast<ConstantInt>(next->getOperand(1));
  else if (next->getOperand(1) == state) stride = dyn_cast<ConstantInt>(next->getOperand(0));
  if (!stride || !stride->getValue()[0]) return std::nullopt;
  for (BasicBlock *block : loop.blocks())
    for (Instruction &instruction : *block) {
      if (isa<DbgInfoIntrinsic>(instruction)) continue;
      if (auto *load = dyn_cast<LoadInst>(&instruction)) {
        if (load->isVolatile() || load->isAtomic() ||
            !load->getType()->isIntegerTy() ||
            load->getType()->getIntegerBitWidth() > 64) return std::nullopt;
      } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
        // Address ABI lowering can outline an ordinary source load and
        // conservatively widen the caller's memory attributes. Inspect the
        // actual reader body; attributes alone cannot prove determinism.
        auto *callee = call->getCalledFunction();
        if (!callee || call->isInlineAsm() || call->hasOperandBundles() ||
            call->isConvergent() || call->isMustTailCall() ||
            call->getFunctionType() != callee->getFunctionType() ||
            call->getCallingConv() != callee->getCallingConv() ||
            !checkedReadBody(*callee)) return std::nullopt;
        // Checked read permission also supports volatile readers. Those
        // supply externally changing state and cannot establish this bound.
        for (Instruction &body : instructions(*callee))
          if (auto *load = dyn_cast<LoadInst>(&body); load && load->isVolatile())
            return std::nullopt;
      } else if (!isa<PHINode>(instruction) && !isa<BinaryOperator>(instruction) &&
                 !isa<CastInst>(instruction) && !isa<CmpInst>(instruction) &&
                 !isa<SelectInst>(instruction) && !isa<GetElementPtrInst>(instruction) &&
                 !isa<BranchInst>(instruction)) return std::nullopt;
      for (Value *operand : instruction.operands())
        if (isa<UndefValue>(operand) || isa<PoisonValue>(operand)) return std::nullopt;
      // A second carried value would enlarge the state space. Interior PHIs
      // are acyclic joins; loop-carried PHIs live at this natural header.
      if (auto *phi = dyn_cast<PHINode>(&instruction); phi && phi != state &&
          phi->getParent() == loop.getHeader()) return std::nullopt;
    }
  return APInt::getMaxValue(state->getType()->getIntegerBitWidth()).getZExtValue();
}
} // namespace ebpfos
