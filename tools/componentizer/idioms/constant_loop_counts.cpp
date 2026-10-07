// SPDX-License-Identifier: GPL-2.0-only
// Express compiler-proven constant loop counts with an independent scalar IV.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct ConstantLoopCounts : PassInfoMixin<ConstantLoopCounts> {
  PreservedAnalyses run(Function &function,FunctionAnalysisManager &analyses) {
    auto &loops=analyses.getResult<LoopAnalysis>(function);
    auto &evolution=analyses.getResult<ScalarEvolutionAnalysis>(function);
    struct Plan {Loop *loop;BranchInst *branch;uint64_t backedges;};
    SmallVector<Plan> plans;
    for (auto *loop:loops.getLoopsInPreorder()) {
      auto *latch=loop->getLoopLatch(),*outside=loop->getLoopPreheader();
      if (!latch || !outside || loop->getExitingBlock()!=latch) continue;
      auto *branch=dyn_cast<BranchInst>(latch->getTerminator());
      if (!branch || !branch->isConditional() ||
          (branch->getSuccessor(0)!=loop->getHeader() && branch->getSuccessor(1)!=loop->getHeader())) continue;
      auto *count=dyn_cast<SCEVConstant>(evolution.getBackedgeTakenCount(loop));
      if (!count || count->getAPInt().getActiveBits()>63) continue;
      plans.push_back({loop,branch,count->getAPInt().getZExtValue()});
    }
    // Collect every proof before modifying IR; do not reuse stale SCEVs.
    for (auto plan:plans) {
      auto *header=plan.loop->getHeader();
      auto *outside=plan.loop->getLoopPreheader(),*latch=plan.loop->getLoopLatch();
      IRBuilder<> builder(plan.branch);builder.SetCurrentDebugLocation(plan.branch->getDebugLoc());
      auto *counter=PHINode::Create(builder.getInt64Ty(),2,"constant.iteration",&*header->begin());
      counter->addIncoming(builder.getInt64(0),outside);
      counter->addIncoming(builder.CreateAdd(counter,builder.getInt64(1)),latch);
      Value *again=builder.CreateICmpULT(counter,builder.getInt64(plan.backedges));
      if (plan.branch->getSuccessor(0)!=header) again=builder.CreateNot(again);
      plan.branch->setCondition(again);
      errs()<<"constant_loop_count "<<function.getName()<<" backedges="<<plan.backedges<<'\n';
    }
    return plans.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"constant-loop-counts",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,FunctionPassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
      if (name!="ebpfos-constant-loop-counts") return false;
      passes.addPass(ConstantLoopCounts());return true;
    });
  }};
}
