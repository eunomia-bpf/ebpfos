// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Diagnostic IR legalization: branch to constant slots of a small record array.
// Keep the original dynamic block as fallback: no bounds are invented, masked,
// clamped or made undefined. The verifier must prove that fallback unreachable.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/CFG.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
inline unsigned constantFieldIndices(llvm::Function &function) {
  using namespace llvm;
  SmallVector<GetElementPtrInst *,8> geps;
  for(auto &i:instructions(function))if(auto *gep=dyn_cast<GetElementPtrInst>(&i))geps.push_back(gep);
  unsigned changed=0;
  for(auto *gep:geps) {
    auto *record=dyn_cast<StructType>(gep->getSourceElementType());
    if(!record || gep->getNumIndices()!=3)continue;
    auto *zero=dyn_cast<ConstantInt>(gep->getOperand(1));
    auto *field=dyn_cast<ConstantInt>(gep->getOperand(2));
    auto *index=gep->getOperand(3);
    if(!zero || !zero->isZero() || !field || field->getZExtValue()>=record->getNumElements() || isa<Constant>(index))continue;
    auto *array=dyn_cast<ArrayType>(record->getElementType(field->getZExtValue()));
    // Expansion cost is deliberately small in this diagnostic; larger arrays
    // retain their source representation and their real verifier verdict.
    if(!array || array->getNumElements()<2 || array->getNumElements()>8)continue;
    auto *block=gep->getParent();if(isa<PHINode>(block->begin()) || block->hasAddressTaken())continue;
    auto *branch=dyn_cast<BranchInst>(block->getTerminator());if(!branch || !branch->isUnconditional() || branch->getSuccessor(0)==block)continue;
    bool local=true;
    for(auto &inst:*block) {
      for(auto *user:inst.users())if(auto *use=dyn_cast<Instruction>(user))
        if(use->getParent()!=block && !isa<DbgInfoIntrinsic>(use))local=false;
      if(&inst==gep)break;
      if(inst.mayReadOrWriteMemory() || inst.mayHaveSideEffects())local=false;
    }
    if(!local)continue;
    for(auto it=gep->getIterator();it!=block->end();++it)
      for(auto *user:it->users())if(auto *use=dyn_cast<Instruction>(user))
        if(use->getParent()!=block && !isa<DbgInfoIntrinsic>(use))local=false;
    if(!local)continue;
    SmallVector<BasicBlock *,8> predecessors(pred_begin(block),pred_end(block));
    auto *dispatch=BasicBlock::Create(function.getContext(),"field.index",&function,block);
    for(auto *pred:predecessors)pred->getTerminator()->replaceUsesOfWith(block,dispatch);
    // The index computation still executes once, at the same source point.
    while(&block->front()!=gep)block->front().moveBefore(*dispatch,dispatch->end());
    IRBuilder<> b(dispatch);b.SetCurrentDebugLocation(gep->getDebugLoc());
    auto *select=b.CreateSwitch(index,block,array->getNumElements());
    auto *successor=branch->getSuccessor(0);
    for(unsigned slot=0;slot<array->getNumElements();slot++) {
      ValueToValueMapTy map;auto *copy=CloneBasicBlock(block,map,".slot",&function);
      for(auto &inst:*copy)RemapInstruction(&inst,map,RF_IgnoreMissingLocals | RF_NoModuleLevelChanges);
      cast<GetElementPtrInst>(map[gep])->setOperand(3,ConstantInt::get(cast<IntegerType>(index->getType()),slot));
      select->addCase(ConstantInt::get(cast<IntegerType>(index->getType()),slot),copy);
      for(auto &phi:successor->phis())phi.addIncoming(phi.getIncomingValueForBlock(block),copy);
    }
    ++changed;
  }
  return changed;
}
