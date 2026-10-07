// SPDX-License-Identifier: GPL-2.0-only
// Express a guarded distance loop's exit in its existing absolute index.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
using namespace llvm::PatternMatch;

// Integer arithmetic/casts can produce poison, but cannot introduce a fresh
// undef choice when their leaves are defined. The entry branch excludes poison.
static bool hasDefinedLeaves(Value *value) {
  SmallVector<Value *, 8> pending{value};
  SmallPtrSet<Value *, 16> seen;
  while (!pending.empty()) {
    Value *current = pending.pop_back_val();
    if (!seen.insert(current).second) continue;
    if (isa<ConstantInt>(current) || isa<FreezeInst>(current)) continue;
    if (auto *argument = dyn_cast<Argument>(current)) {
      if (argument->hasAttribute(Attribute::NoUndef)) continue;
      return false;
    }
    auto *instruction = dyn_cast<Instruction>(current);
    if (!instruction || !instruction->getType()->isIntegerTy() ||
        (!isa<BinaryOperator>(instruction) && !isa<CastInst>(instruction))) return false;
    for (Value *operand : instruction->operands()) {
      if (!operand->getType()->isIntegerTy()) return false;
      pending.push_back(operand);
    }
  }
  return true;
}

struct CoupledBounds : PassInfoMixin<CoupledBounds> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &manager) {
    if (function.isDeclaration()) return PreservedAnalyses::all();
    auto &loops = manager.getResult<LoopAnalysis>(function);
    auto &dominators = manager.getResult<DominatorTreeAnalysis>(function);
    const DataLayout &layout = function.getParent()->getDataLayout();
    unsigned changed = 0;
    for (Loop *loop : loops.getLoopsInPreorder()) {
      BasicBlock *header = loop->getHeader(), *preheader = loop->getLoopPreheader();
      BasicBlock *latch = loop->getLoopLatch();
      if (!preheader || !latch) continue;
      auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
      if (!branch || !branch->isConditional() ||
          (branch->getSuccessor(0) == header) == (branch->getSuccessor(1) == header)) continue;
      unsigned before = changed;
      auto *condition = dyn_cast<ICmpInst>(branch->getCondition());
      if (!condition || !condition->isEquality()) continue;
      for (unsigned side = 0; side < 2; ++side) {
        auto *distance = dyn_cast<ZExtInst>(condition->getOperand(side));
        auto *next = dyn_cast<BinaryOperator>(condition->getOperand(1-side));
        if (!distance || !next || next->getOpcode() != Instruction::Add) continue;
        auto *difference = dyn_cast<BinaryOperator>(distance->getOperand(0));
        if (!difference || difference->getOpcode() != Instruction::Sub ||
            !difference->getType()->isIntegerTy()) continue;
        Value *end = difference->getOperand(0), *start = difference->getOperand(1);
        Value *counterValue = nullptr;
        if (!match(next, m_Add(m_Value(counterValue), m_One())) &&
            !match(next, m_Add(m_One(), m_Value(counterValue)))) continue;
        auto *counter = dyn_cast<PHINode>(counterValue);
        if (!counter || !loop->isLoopInvariant(start) || !loop->isLoopInvariant(end)) continue;
        if (counter->getParent() != header || counter->getNumIncomingValues() != 2 ||
            counter->getIncomingValueForBlock(latch) != next ||
            !match(counter->getIncomingValueForBlock(preheader), m_Zero())) continue;
        // Guarded unsigned subtraction widens exactly: (end-start)+start=end.
        // No equality is assumed and no new run-time condition is introduced.
        // Undef cannot supply the bounds; poison in the dominating comparison
        // already makes entry undefined, so no additional poison fact is needed.
        if (isImpliedByDomCondition(ICmpInst::ICMP_ULT, start, end,
              preheader->getTerminator(), layout) != true ||
            !hasDefinedLeaves(start) || !hasDefinedLeaves(end)) continue;
        for (PHINode &index : header->phis()) {
          if (index.getType() != counter->getType() || index.getNumIncomingValues() != 2) continue;
          auto *initial = dyn_cast<ZExtInst>(index.getIncomingValueForBlock(preheader));
          auto *advance = dyn_cast<BinaryOperator>(index.getIncomingValueForBlock(latch));
          if (!initial || initial->getOperand(0) != start || !advance ||
              !dominators.dominates(advance, condition) ||
              (!match(advance, m_Add(m_Specific(&index), m_One())) &&
               !match(advance, m_Add(m_One(), m_Specific(&index))))) continue;
          IRBuilder<> builder(condition);
          Value *absoluteEnd = builder.CreateZExt(end, index.getType(), "coupled.end");
          condition->setOperand(side, absoluteEnd);
          condition->setOperand(1-side, advance);
          errs() << "COUPLED_BOUND " << function.getName() << '\n';
          ++changed;
          break;
        }
        if (changed != before) break;
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "coupled-bounds", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          FunctionPassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-coupled-bounds") return false;
        manager.addPass(CoupledBounds()); return true;
      });
    }};
}
