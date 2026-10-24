// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/finite_memory_loop_iterators.h"
#include "llvm/Analysis/ValueTracking.h"

namespace component_link {
// Subtracting min(remaining, nonzero chunk) strictly decreases a nonzero
// unsigned word. Continuing only while the result is nonzero permits at most
// 2^width-1 backedges. This bound needs no progress promise or effect model;
// all original effects, nested loops and source exits remain in place.
inline std::optional<unsigned> decreasingSourceLoopBits(llvm::Loop &loop,
    llvm::DominatorTree &dominance) {
  using namespace llvm;
  auto *latch=loop.getLoopLatch();
  auto *branch=latch?dyn_cast<BranchInst>(latch->getTerminator()):nullptr;
  if(!branch || !branch->isConditional())return std::nullopt;
  unsigned inside=branch->getSuccessor(0)==loop.getHeader()?0:1;
  if(branch->getSuccessor(inside)!=loop.getHeader() || loop.contains(branch->getSuccessor(1-inside)))return std::nullopt;
  auto *test=dyn_cast<ICmpInst>(branch->getCondition());
  if(!test || !test->isEquality())return std::nullopt;
  bool nonzero=(test->getPredicate()==CmpInst::ICMP_NE)==(inside==0);
  if(!nonzero)return std::nullopt;
  Value *value=test->getOperand(0),*zero=test->getOperand(1);
  if(isa<ConstantInt>(value))std::swap(value,zero);
  auto *constant=dyn_cast<ConstantInt>(zero);
  auto *subtract=dyn_cast<BinaryOperator>(value);
  if(!constant || !constant->isZero() || !subtract || subtract->getOpcode()!=Instruction::Sub ||
      !subtract->getType()->isIntegerTy() || subtract->getType()->getIntegerBitWidth()>64)return std::nullopt;
  auto *phi=dyn_cast<PHINode>(subtract->getOperand(0));
  auto *minimum=dyn_cast<IntrinsicInst>(subtract->getOperand(1));
  if(!phi || phi->getParent()!=loop.getHeader() || phi->getNumIncomingValues()!=2 ||
      phi->getIncomingValueForBlock(latch)!=subtract || !minimum || minimum->getIntrinsicID()!=Intrinsic::umin)return std::nullopt;
  Value *chunk=nullptr;
  if(minimum->getArgOperand(0)==phi)chunk=minimum->getArgOperand(1);
  else if(minimum->getArgOperand(1)==phi)chunk=minimum->getArgOperand(0);
  if(!chunk || !isKnownNonZero(chunk,loop.getHeader()->getModule()->getDataLayout(),0,nullptr,subtract,&dominance))return std::nullopt;
  // A dominating iterator already represents this backedge. Child iterators
  // that run only on some body paths do not represent the outer count.
  for(BasicBlock *block:loop.blocks())for(Instruction &instruction:*block)
    if(auto *call=dyn_cast<CallBase>(&instruction))if(auto *callee=call->getCalledFunction();
        callee && callee->isDeclaration() && callee->getSection()==".ksyms" &&
        ebpfos::nativeEssentialName(callee->getName())=="bpf_iter_num_next" &&
        dominance.dominates(call,branch))return std::nullopt;
  return phi->getType()->getIntegerBitWidth();
}
struct DecreasingSourceLoopIterators : llvm::PassInfoMixin<DecreasingSourceLoopIterators> {
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    struct Plan {Function *function;BasicBlock *header;unsigned bits;};SmallVector<Plan,8> plans;
    for(Function &function:module)if(!function.isDeclaration()) {
      auto &loops=functions.getResult<LoopAnalysis>(function);
      auto &dominance=functions.getResult<DominatorTreeAnalysis>(function);
      for(Loop *loop:loops.getLoopsInPreorder())
        if(auto bits=decreasingSourceLoopBits(*loop,dominance);bits && ebpfos::loopBackedgeExit(*loop,dominance))
          plans.push_back({&function,loop->getHeader(),*bits});
    }
    bool changed=false;
    for(auto plan:llvm::reverse(plans)) {
      auto &loops=functions.getResult<LoopAnalysis>(*plan.function);
      auto &dominance=functions.getResult<DominatorTreeAnalysis>(*plan.function);
      Loop *loop=loops.getLoopFor(plan.header);
      if(!loop || loop->getHeader()!=plan.header)continue;
      bool lowered=ebpfos::FiniteMemoryLoopIterators::lower(*plan.function,*loop,plan.bits,dominance,loops);
      if(lowered) {
        errs()<<"decreasing_source_loop "<<plan.function->getName()<<" bits="<<plan.bits<<'\n';
        changed=true;functions.invalidate(*plan.function,PreservedAnalyses::none());
      }
    }
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
} // namespace component_link
