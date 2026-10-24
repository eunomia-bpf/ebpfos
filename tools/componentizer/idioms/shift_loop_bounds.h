// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "loop_backedge_exit.h"
#include "llvm/ADT/ScopeExit.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include <functional>
namespace ebpfos {
// Every carried logical right shift clears at least one bit per traversal.
// Once these words are zero, the original continuation must be false. Other
// carried results and all source effects remain untouched. This is a source
// iteration bound, independent of mustprogress, memory or verifier budgets.
inline std::optional<unsigned> shiftSourceLoopBits(llvm::Loop &loop,
    llvm::DominatorTree &dominance) {
  using namespace llvm;
  auto exit=loopBackedgeExit(loop,dominance);if(!exit)return {};
  auto *test=dyn_cast<BranchInst>(exit->exiting->getTerminator());
  if(!test||!test->isConditional())return {};
  unsigned inside=loop.contains(test->getSuccessor(0))?0:1;
  if(loop.contains(test->getSuccessor(inside))==loop.contains(test->getSuccessor(1-inside)))return {};
  auto *latch=loop.getLoopLatch();DenseMap<Value *,Constant *> zeros;unsigned steps=0;
  for(PHINode &phi:loop.getHeader()->phis()) {
    if(!phi.getType()->isIntegerTy()||phi.getType()->getIntegerBitWidth()>64||phi.getNumIncomingValues()!=2)continue;
    auto *update=dyn_cast<BinaryOperator>(phi.getIncomingValueForBlock(latch));
    if(!update||update->getOpcode()!=Instruction::LShr||update->getOperand(0)!=&phi)continue;
    auto *amount=dyn_cast<ConstantInt>(update->getOperand(1));unsigned width=phi.getType()->getIntegerBitWidth();
    if(!amount||amount->isZero()||amount->getValue().uge(width))continue;
    unsigned shift=amount->getZExtValue();steps=std::max(steps,(width+shift-1)/shift);
    zeros[&phi]=ConstantInt::get(phi.getType(),0);
  }
  if(!steps)return {};
  const auto &layout=test->getModule()->getDataLayout();SmallPtrSet<Value *,32> active;
  std::function<Value *(Value *)> reduce=[&](Value *value)->Value * {
    if(auto i=zeros.find(value);i!=zeros.end())return i->second;
    if(isa<Constant>(value))return value;
    auto *instruction=dyn_cast<Instruction>(value);
    if(!instruction||active.size()>=64||!active.insert(value).second)return value;
    auto finish=make_scope_exit([&]{active.erase(value);});
    if(auto *select=dyn_cast<SelectInst>(instruction)) {
      auto *condition=dyn_cast<ConstantInt>(reduce(select->getCondition()));
      if(condition)return reduce(select->getOperand(condition->isZero()?2:1));
      auto *yes=reduce(select->getTrueValue()),*no=reduce(select->getFalseValue());
      return yes==no?yes:value;
    }
    if(!isa<BinaryOperator>(instruction)&&!isa<CastInst>(instruction)&&!isa<ICmpInst>(instruction))return value;
    SmallVector<Constant *,4> operands;
    for(Value *operand:instruction->operands()) {
      auto *constant=dyn_cast<Constant>(reduce(operand));if(!constant)return value;operands.push_back(constant);
    }
    auto *constant=ConstantFoldInstOperands(instruction,operands,layout);return constant?constant:value;
  };
  auto *condition=dyn_cast<ConstantInt>(reduce(test->getCondition()));
  if(!condition||!condition->getType()->isIntegerTy(1)||condition->isZero()!=(inside==0))return {};
  // Already represented backedges need no additional iterator layer.
  for(BasicBlock *block:loop.blocks())for(Instruction &instruction:*block)
    if(auto *call=dyn_cast<CallBase>(&instruction))if(auto *callee=call->getCalledFunction();
        callee&&callee->isDeclaration()&&callee->getSection()==".ksyms"&&
        callee->getName()=="bpf_iter_num_next"&&dominance.dominates(call,exit->backedge))return {};
  // 2^bits successful advances exceed the maximum number of backedges.
  return Log2_64_Ceil(uint64_t(steps)+1);
}
} // namespace ebpfos
