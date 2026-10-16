// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// Preserve an existing call-result range. For the exact range [0,2),
// nonzero and the low bit are identical, including poison propagation.
// Express the low bit late, after InstCombine, so BPF does not materialize
// a second Boolean with a conditional branch. No range is inferred here.
inline unsigned lowerBinaryCallResults(llvm::Module &module) {
 using namespace llvm;
 if(!Triple(module.getTargetTriple()).isBPF())return 0;
 SmallVector<ICmpInst *,8> work;
 for(auto &function:module)for(auto &block:function)for(auto &instruction:block) {
  auto *comparison=dyn_cast<ICmpInst>(&instruction);
  if(!comparison || comparison->getPredicate()!=ICmpInst::ICMP_NE)continue;
  auto *call=dyn_cast<CallInst>(comparison->getOperand(0));
  auto *zero=dyn_cast<ConstantInt>(comparison->getOperand(1));
  if(!call || !zero || !zero->isZero() || !call->getType()->isIntegerTy() ||
     call->getType()->isIntegerTy(1))continue;
  auto *range=call->getMetadata(LLVMContext::MD_range);
  if(!range || range->getNumOperands()!=2)continue;
  auto *low=mdconst::dyn_extract<ConstantInt>(range->getOperand(0));
  auto *high=mdconst::dyn_extract<ConstantInt>(range->getOperand(1));
  if(low && high && low->getType()==call->getType() && high->getType()==call->getType() &&
     low->isZero() && high->equalsInt(2))work.push_back(comparison);
 }
 for(auto *comparison:work) {
  IRBuilder<> builder(comparison);builder.SetCurrentDebugLocation(comparison->getDebugLoc());
  auto *bit=cast<Instruction>(builder.CreateTrunc(comparison->getOperand(0),builder.getInt1Ty(),"binary.result"));
  bit->copyMetadata(*comparison);comparison->replaceAllUsesWith(bit);
  errs()<<"binary_call_result "<<comparison->getFunction()->getName()<<'\n';
  comparison->eraseFromParent();
 }
 return work.size();
}
} // namespace ebpfos
