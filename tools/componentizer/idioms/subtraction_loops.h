// SPDX-License-Identifier: GPL-2.0-only
// Replace pure unsigned repeated subtraction with its quotient/remainder.
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
using namespace llvm::PatternMatch;
namespace ebpfos {
inline bool entryProvesNoUnderflow(BasicBlock *header, Value *initial, Value *divisor,
                           DominatorTree &tree, const DataLayout &layout, bool strict) {
  for (auto *node = tree.getNode(header)->getIDom(); node; node = node->getIDom()) {
    auto *branch = dyn_cast<BranchInst>(node->getBlock()->getTerminator());
    if (!branch || !branch->isConditional()) continue;
    // The other arm can rejoin at the successor, bypassing the guard.
    auto predicate = strict ? ICmpInst::ICMP_UGT : ICmpInst::ICMP_UGE;
    for (unsigned edge : {0u, 1u}) {
      if (!tree.dominates(BasicBlockEdge(branch->getParent(), branch->getSuccessor(edge)),
                          header)) continue;
      if (isImpliedCondition(branch->getCondition(), predicate,
                             initial, divisor, layout, edge == 0) == true) return true;
    }
  }
  return false;
}
struct SubtractionLoops : PassInfoMixin<SubtractionLoops> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto &loops = analyses.getResult<LoopAnalysis>(function);
    auto &tree = analyses.getResult<DominatorTreeAnalysis>(function);
    SmallVector<Loop *, 8> candidates;
    for (Loop *loop : loops.getLoopsInPreorder())
      if (loop->getNumBlocks() == 1) candidates.push_back(loop);
    unsigned changes = 0;
    for (Loop *loop : candidates) {
      auto *header = loop->getHeader();
      auto *outside = loop->getLoopPredecessor();
      auto *exit = loop->getExitBlock();
      auto *branch = dyn_cast<BranchInst>(header->getTerminator());
      if (!outside || !exit || !branch || !branch->isConditional()) continue;
      auto *condition = dyn_cast<ICmpInst>(branch->getCondition());
      if (!condition) continue;
      bool trueExit = branch->getSuccessor(0) == exit;
      auto again = trueExit ? condition->getInversePredicate() : condition->getPredicate();
      bool strict = again == ICmpInst::ICMP_UGT;
      if (!strict && again != ICmpInst::ICMP_UGE) continue;
      auto *subtract = dyn_cast<BinaryOperator>(condition->getOperand(0));
      if (!subtract || subtract->getOpcode() != Instruction::Sub) continue;
      auto *remaining = dyn_cast<PHINode>(subtract->getOperand(0));
      Value *divisor = subtract->getOperand(1);
      if (!remaining || !remaining->getType()->isIntegerTy() || remaining->getType()->getIntegerBitWidth()>64 || remaining->getParent() != header || remaining->getNumIncomingValues() != 2 ||
          remaining->getIncomingValueForBlock(header) != subtract ||
          condition->getOperand(1) != divisor || !loop->isLoopInvariant(divisor)) continue;
      Value *initial = remaining->getIncomingValueForBlock(outside);
      // Do not rewrite shared undef/poison constants across the module.
      if ((isa<Constant>(initial) && !isa<ConstantInt>(initial)) ||
          (isa<Constant>(divisor) && !isa<ConstantInt>(divisor))) continue;
      auto schedulable = [](Value *value) {
        auto *definition = dyn_cast<Instruction>(value);
        return !definition || !definition->isTerminator();
      };
      if (!schedulable(initial) || !schedulable(divisor)) continue;
      // At entry at least one subtraction occurs, without unsigned underflow.
      if (!entryProvesNoUnderflow(header, initial, divisor, tree, function.getParent()->getDataLayout(), strict)) continue;
      SmallPtrSet<Instruction *, 16> allowed{remaining, subtract, condition, branch};
      struct Accumulator { PHINode *phi; BinaryOperator *update; ConstantInt *step; };
      SmallVector<Accumulator, 4> accumulators;
      bool valid = true;
      for (PHINode &phi : header->phis()) {
        if (&phi == remaining) continue;
        if (!phi.getType()->isIntegerTy() || phi.getType()->getIntegerBitWidth()>64 ||
            phi.getNumIncomingValues() != 2) { valid = false; break; }
        auto *update = dyn_cast<BinaryOperator>(phi.getIncomingValueForBlock(header));
        Value *step = nullptr;
        if (!update || !match(update, m_Add(m_Specific(&phi), m_Value(step)))) { valid = false; break; }
        auto *constant = dyn_cast<ConstantInt>(step);
        if (!constant) { valid = false; break; }
        accumulators.push_back({&phi, update, constant});
        allowed.insert(&phi); allowed.insert(update);
      }
      // No memory, calls, volatile/atomic effects, or intermediate results
      // escape. Observable iteration effects cannot be summarized this way.
      for (Instruction &instruction : *header) {
        if (isa<DbgInfoIntrinsic>(instruction)) continue;
        if (!allowed.contains(&instruction)) { valid = false; break; }
        for (User *user : instruction.users()) {
          auto *use = dyn_cast<Instruction>(user);
          if (!use || isa<DbgInfoIntrinsic>(use)) continue;
          if (use->getParent() == header) {
            if (!allowed.contains(use)) valid = false;
          } else if (&instruction != subtract) {
            bool finalAccumulator = false;
            for (auto a : accumulators) finalAccumulator |= &instruction == a.update;
            if (!finalAccumulator) valid = false;
          }
        }
      }
      if (!valid) continue;
      // Lowering an opaque source operation can leave mustprogress metadata
      // after removing the operation that supplied progress. Keep the source
      // zero-divisor behavior unless an actual value/edge proof excludes it.
      bool nonzero = isKnownNonZero(divisor, function.getParent()->getDataLayout(),
                                    0, nullptr, header->getTerminator(), &tree);
      // A source-pure loop's original progress promise excludes D=0 from
      // defined executions: its arithmetic cannot make observable progress.
      // A late mustprogress tag alone is insufficient after effect lowering.
      nonzero |= branch->getMetadata("ebpfos.source.pure-progress") != nullptr;
      // Undef may choose differently at each use. Freeze selected SSA values
      // at their definition, including the existing entry comparison, so its
      // no-underflow proof and the quotient use the same choices. This refines
      // undefined behavior without changing any source-defined execution.
      auto stable = [&](Value *value) -> Value * {
        if (isGuaranteedNotToBeUndefOrPoison(value, nullptr,
                header->getTerminator(), &tree)) return value;
        Instruction *point = &*function.getEntryBlock().getFirstInsertionPt();
        if (auto *definition = dyn_cast<Instruction>(value))
          point = isa<PHINode>(definition) ?
              &*definition->getParent()->getFirstInsertionPt() : definition->getNextNode();
        IRBuilder<> freezeBuilder(point);
        auto *frozen = cast<Instruction>(freezeBuilder.CreateFreeze(value, "subtraction.stable"));
        value->replaceAllUsesWith(frozen);
        frozen->setOperand(0, value);
        return frozen;
      };
      initial = stable(initial);
      divisor = stable(divisor);
      BasicBlock *preheader = loop->getLoopPreheader();
      if (!preheader) preheader = SplitEdge(outside, header, &tree, &loops);
      if (!preheader) continue;
      BasicBlock *arithmetic = preheader;
      if (!nonzero) {
        // At D=0 the unsigned source backedge is always taken; the exit
        // stores never execute. Clone its scalar state, retain the infinite
        // backedge, and form no division/remainder on this path.
        ValueToValueMapTy mapping;
        auto *zero = CloneBasicBlock(header, mapping, "subtraction.zero", &function);
        zero->moveBefore(header);mapping[header] = zero;
        for (Instruction &instruction : *zero)
          RemapInstruction(&instruction, mapping,
                           RF_IgnoreMissingLocals | RF_NoModuleLevelChanges);
        auto *terminator = zero->getTerminator();
        BranchInst::Create(zero, terminator);terminator->eraseFromParent();
        function.removeFnAttr(Attribute::MustProgress);
        function.removeFnAttr(Attribute::WillReturn);
        arithmetic = BasicBlock::Create(function.getContext(), "subtraction.positive", &function, header);
        BranchInst::Create(header, arithmetic);
        for (PHINode &phi : header->phis())
          phi.replaceIncomingBlockWith(preheader, arithmetic);
        IRBuilder<> guard(preheader->getTerminator());
        Value *positive = guard.CreateICmpNE(divisor, ConstantInt::get(divisor->getType(), 0));
        auto *old = preheader->getTerminator();
        BranchInst::Create(arithmetic, zero, positive, old);old->eraseFromParent();
      }
      IRBuilder<> builder(arithmetic->getTerminator());
      builder.SetCurrentDebugLocation(subtract->getDebugLoc());
      // With a strict backedge the final value lies in [1, D]. The
      // dominating X > D guard permits shifting that interval down by one.
      auto *one = ConstantInt::get(initial->getType(), 1);
      Value *dividend = strict ? builder.CreateSub(initial, one) : initial;
      Value *quotient = builder.CreateUDiv(dividend, divisor, "subtraction.quotient");
      Value *remainder = builder.CreateURem(dividend, divisor, "subtraction.remainder");
      if (strict) remainder = builder.CreateAdd(remainder, one);
      auto replaceExternal = [&](Instruction *old, Value *value) {
        old->replaceUsesWithIf(value, [&](Use &use) {
          auto *instruction = dyn_cast<Instruction>(use.getUser());
          return instruction && instruction->getParent() != header;
        });
      };
      replaceExternal(subtract, remainder);
      for (auto a : accumulators) {
        Value *start = a.phi->getIncomingValueForBlock(arithmetic);
        // Each accumulator has its own modular arithmetic. A narrower
        // quotient counter wraps at its original width; a wider one retains
        // the complete quotient. Cast before multiplying the source step.
        Value *count = builder.CreateZExtOrTrunc(quotient,a.phi->getType());
        Value *final = builder.CreateAdd(start, builder.CreateMul(count, a.step), "subtraction.accumulator");
        replaceExternal(a.update, final);
      }
      BranchInst::Create(exit, branch);
      branch->eraseFromParent();
      for (PHINode &phi : header->phis()) phi.removeIncomingValue(header, false);
      loops.erase(loop);
      tree.recalculate(function);
      ++changes;
    }
    if (changes) errs() << "SUBTRACTION_LOOPS " << function.getName() << " loops=" << changes << '\n';
    return changes ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
