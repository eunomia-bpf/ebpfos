// SPDX-License-Identifier: GPL-2.0-only
// Express compiler-proven constant loop counts with an independent scalar IV.
#include "checked_loop_backedges.h"
#include "../component_link/decreasing_source_loops.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/ScalarEvolutionExpander.h"
#include "llvm/Transforms/Utils/LCSSA.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Scalar/EarlyCSE.h"
#include "llvm/Transforms/Scalar/GVN.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "finite_effect_loops.h"
#include "subtraction_loops.h"
#include "source_loop_progress.h"
#include "halving_loop_bounds.h"
#include "scalar_shift_counts.h"
#include "scalar_pair_progress.h"
#include "bounded_loop_callbacks.h"
#include "finite_loop_calls.h"
using namespace llvm;
namespace {
struct FiniteEffectCleanup : PassInfoMixin<FiniteEffectCleanup> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    // Summarize only pure, source-proven repeated subtraction before the
    // existing finite-effect cleanup. Other loops retain their original SSA.
    auto subtraction = ebpfos::SubtractionLoops().run(function, analyses);
    bool summarized = !subtraction.areAllPreserved();
    if (summarized) analyses.invalidate(function, subtraction);
    ebpfos::FiniteEffectLoops effects;
    auto preserved = effects.run(function, analyses);
    if (!effects.unrolled) return summarized ? PreservedAnalyses::none() : preserved;
    analyses.invalidate(function, preserved);
    // Only simplify effects we actually exposed. Running InstCombine on
    // unrelated functions after late zero-count lowering recreates ctpop
    // expressions in bitmap-loop exits and loses verifier-visible progress.
    FunctionPassManager cleanup;
    cleanup.addPass(SROAPass(SROAOptions::ModifyCFG));
    cleanup.addPass(EarlyCSEPass());
    cleanup.addPass(GVNPass());
    cleanup.addPass(InstCombinePass());
    cleanup.addPass(SimplifyCFGPass());
    cleanup.run(function, analyses);
    return PreservedAnalyses::none();
  }
};
// Expose only the newly proved geometric guard to subsequent loop analysis.
// An unconditional late InstCombine can undo unrelated zero-count lowering.
struct CanonicalHalvingLoopBounds : PassInfoMixin<CanonicalHalvingLoopBounds> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto preserved=ebpfos::HalvingLoopBounds().run(function,analyses);
    if(preserved.areAllPreserved())return preserved;
    analyses.invalidate(function,preserved);
    InstCombinePass().run(function,analyses);
    return PreservedAnalyses::none();
  }
};
bool addressCondition(Value *value, SmallPtrSetImpl<Value *> &seen) {
  if (value->getType()->isPointerTy()) return true;
  if (!seen.insert(value).second) return false;
  auto *operation=dyn_cast<Operator>(value);
  if (!operation) return false;
  // An integer loaded through a pointer is still an ordinary scalar test.
  // Follow value computations, not memory addresses or callee arguments.
  if (operation->getOpcode()==Instruction::Load ||
      operation->getOpcode()==Instruction::Call ||
      operation->getOpcode()==Instruction::Invoke) return false;
  for (Value *operand:operation->operands())
    if (operand->getType()->isIntegerTy() || operand->getType()->isPointerTy())
      if (addressCondition(operand,seen)) return true;
  return false;
}
bool integerCount(const SCEV *expression) {
  if (isa<SCEVCouldNotCompute>(expression)) return false;
  if (!expression->getType()->isIntegerTy()) return false;
  if (isa<SCEVConstant>(expression)) return true;
  if (auto *unknown=dyn_cast<SCEVUnknown>(expression)) {
    // Scalar leaves must be actual integer values, not pointer conversions.
    auto *operation=dyn_cast<Operator>(unknown->getValue());
    return !operation || operation->getOpcode()!=Instruction::PtrToInt;
  }
  if (auto *cast=dyn_cast<SCEVCastExpr>(expression)) return integerCount(cast->getOperand());
  if (auto *divide=dyn_cast<SCEVUDivExpr>(expression))
    return integerCount(divide->getLHS()) && integerCount(divide->getRHS());
  if (auto *operation=dyn_cast<SCEVNAryExpr>(expression)) {
    if (isa<SCEVAddRecExpr>(operation)) return false;
    for (auto *operand:operation->operands()) if (!integerCount(operand)) return false;
    return true;
  }
  return false;
}
struct ConstantLoopCounts : PassInfoMixin<ConstantLoopCounts> {
  bool symbolic;
  explicit ConstantLoopCounts(bool symbolic=false):symbolic(symbolic) {}
  PreservedAnalyses run(Function &function,FunctionAnalysisManager &analyses) {
    auto &loops=analyses.getResult<LoopAnalysis>(function);
    auto &evolution=analyses.getResult<ScalarEvolutionAnalysis>(function);
    SCEVExpander expander(evolution,function.getParent()->getDataLayout(),"exact.loop.count");
    struct Plan {Loop *loop;BranchInst *branch;const SCEV *backedges;Value *expanded=nullptr;bool bound=false;};
    SmallVector<Plan> plans;
    for (auto *loop:loops.getLoopsInPreorder()) {
      auto *latch=loop->getLoopLatch(),*outside=loop->getLoopPreheader();
      if (!latch || !outside) continue;
      auto *branch=dyn_cast<BranchInst>(latch->getTerminator());
      if (!branch || !branch->isConditional() ||
          (branch->getSuccessor(0)!=loop->getHeader() && branch->getSuccessor(1)!=loop->getHeader())) continue;
      // An early exit prevents an exact count, but SCEV may still prove a
      // constant upper bound from a source pointer range. Preserve every
      // original test and effect, adding only that proved redundant bound.
      // Capture the proof before checked address lowering obscures the
      // relationship between the cursor and its end pointer.
      if (loop->getExitingBlock()!=latch) {
        SmallPtrSet<Value *,32> conditionValues;
        auto *maximum=dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
        if (symbolic && maximum && maximum->getAPInt().getActiveBits()<=63 &&
            addressCondition(branch->getCondition(),conditionValues))
          plans.push_back({loop,branch,maximum,nullptr,true});
        continue;
      }
      const SCEV *count=evolution.getBackedgeTakenCount(loop);
      auto *constant=dyn_cast<SCEVConstant>(count);
      if (constant) {
        if (constant->getAPInt().getActiveBits()>63) continue;
      } else {
        SmallPtrSet<Value *,32> conditionValues;
        if (!addressCondition(branch->getCondition(),conditionValues)) continue;
        if (!symbolic || !integerCount(count) || count->getType()->getIntegerBitWidth()>64 ||
            !evolution.isLoopInvariant(count,loop) || !expander.isSafeToExpandAt(count,outside->getTerminator())) continue;
        auto *maximum=dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
        if (!maximum || maximum->getAPInt().getActiveBits()>63) continue;
      }
      plans.push_back({loop,branch,count});
    }
    // Collect every proof before modifying IR; do not reuse stale SCEVs.
    // Expand the invariant arithmetic before changing any loop condition.
    // integerCount excludes recurrence expansion that would edit other loops.
    for (auto &plan:plans)
      plan.expanded=expander.expandCodeFor(plan.backedges,plan.backedges->getType(),plan.loop->getLoopPreheader()->getTerminator());
    for (auto plan:plans) {
      auto *header=plan.loop->getHeader();
      auto *outside=plan.loop->getLoopPreheader(),*latch=plan.loop->getLoopLatch();
      IRBuilder<> builder(plan.branch);builder.SetCurrentDebugLocation(plan.branch->getDebugLoc());
      auto *counter=PHINode::Create(builder.getInt64Ty(),2,"constant.iteration",&*header->begin());
      counter->addIncoming(builder.getInt64(0),outside);
      counter->addIncoming(builder.CreateAdd(counter,builder.getInt64(1)),latch);
      Value *backedges=builder.CreateZExtOrTrunc(plan.expanded,builder.getInt64Ty());
      Value *again=builder.CreateICmpULT(counter,backedges);
      if (plan.bound) {
        Value *source=plan.branch->getCondition();
        if (plan.branch->getSuccessor(0)!=header)source=builder.CreateNot(source);
        again=builder.CreateAnd(source,again);
      }
      if (plan.branch->getSuccessor(0)!=header) again=builder.CreateNot(again);
      plan.branch->setCondition(again);
      errs()<<(plan.bound?"source_loop_bound ":isa<SCEVConstant>(plan.backedges)?"constant_loop_count ":"exact_loop_count ")
          <<function.getName()<<" backedges="<<*plan.backedges<<'\n';
    }
    return plans.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"constant-loop-counts",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
      if (name=="ebpfos-checked-loop-backedges") {
        passes.addPass(ebpfos::CheckedLoopBackedges()); return true;
      }
      if (name=="ebpfos-source-loop-iterators") {
        // Preserve the complete outer source transition before leaf counters
        // introduce iterator calls and remove source progress metadata.
        passes.addPass(ebpfos::FiniteMemoryLoopIterators(true,
            [](Loop &loop,DominatorTree &dominance) {
              return component_link::decreasingSourceLoopBits(loop,dominance).has_value();
            }));
        passes.addPass(ebpfos::SourceLoopIterators()); return true;
      }
      if (name=="ebpfos-finite-loop-calls") {
        passes.addPass(ebpfos::FiniteLoopCalls()); return true;
      }
      if (name=="ebpfos-finite-loop-call-bounds") {
        passes.addPass(ebpfos::FiniteLoopCallBounds()); return true;
      }
      if (name=="ebpfos-bounded-loop-callbacks") {
        passes.addPass(ebpfos::BoundedLoopCallbacks()); return true;
      }
      if (name=="ebpfos-source-loop-progress") {
        passes.addPass(ebpfos::SourcePureProgress()); return true;
      }
      if (name=="ebpfos-scalar-computations") {
        passes.addPass(ebpfos::ScalarComputations()); return true;
      }
      if (name!="ebpfos-scalar-shift-counts") return false;
      passes.addPass(ebpfos::ScalarShiftCounts()); return true;
    });
    builder.registerPipelineParsingCallback([](StringRef name,FunctionPassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
      if (name=="ebpfos-scalar-pair-progress") {
        passes.addPass(ebpfos::ScalarPairProgress()); return true;
      }
      if (name=="ebpfos-subtraction-loops") {
        passes.addPass(ebpfos::SubtractionLoops()); return true;
      }
      if (name=="ebpfos-finite-effect-loops") {
        // Late source-field proofs also consume pointer SSA. Canonicalizing
        // every unrelated loop into LCSSA can introduce pointer PHIs that
        // invalidate those proofs even when no effect loop is unrolled.
        // The effect pass canonicalizes only an exact, selected loop.
        passes.addPass(FiniteEffectCleanup());
        return true;
      }
      if (name!="ebpfos-constant-loop-counts" && name!="ebpfos-exact-loop-counts") return false;
      passes.addPass(ConstantLoopCounts(name=="ebpfos-exact-loop-counts"));
      passes.addPass(CanonicalHalvingLoopBounds());return true;
    });
  }};
}
