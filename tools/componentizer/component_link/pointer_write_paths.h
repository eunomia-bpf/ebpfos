// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
namespace component_link {
// Keep original pointer operands on distinct source paths through a terminal
// write region. Equal address bits do not establish interchangeable allocation
// provenance. Clone the actual acyclic suffix instead of substituting pointers.
inline unsigned retainPointerWritePaths(llvm::Module &module) {
 using namespace llvm;unsigned count=0;
 for(Function &function:module) {
  if(function.isDeclaration() || function.hasFnAttribute("ebpfos.pointer.write.paths"))continue;
  SmallVector<BasicBlock *,8> heads;SmallPtrSet<BasicBlock *,16> removed;
  for(BasicBlock &block:function)for(PHINode &phi:block.phis()) {
   if(!phi.getType()->isPointerTy() || phi.getType()->getPointerAddressSpace() || phi.getNumIncomingValues()!=2)continue;
   bool loaded=false,object=false;
   for(Value *value:phi.incoming_values()) {
    loaded |= isa<LoadInst>(value);
    auto *base=getUnderlyingObject(value);object |= isa<Argument>(base) || isa<GlobalVariable>(base);
   }
   if(loaded && object) {heads.push_back(&block);break;}
  }
  bool changed=false;
  for(BasicBlock *head:heads) {
   if(removed.contains(head))continue;
   SmallVector<BasicBlock *,2> incoming(predecessors(head));
   if(incoming.size()!=2 || incoming[0]==incoming[1])continue;
   bool valid=true;
   for(auto *predecessor:incoming)if(llvm::count(successors(predecessor),head)!=1)valid=false;
   SmallVector<BasicBlock *,16> region;SmallPtrSet<BasicBlock *,16> visited,active;
   std::function<void(BasicBlock *)> collect=[&](BasicBlock *block) {
    if(!valid)return;
    if(active.contains(block)) {valid=false;return;}
    if(!visited.insert(block).second)return;
    if(block->hasAddressTaken() || block->isEHPad()) {valid=false;return;}
    active.insert(block);region.push_back(block);
    auto *term=block->getTerminator();
    if(!isa<BranchInst>(term) && !isa<ReturnInst>(term) && !isa<UnreachableInst>(term))valid=false;
    for(auto *next:successors(block))collect(next);
    active.erase(block);
   };
   collect(head);if(!valid)continue;
   bool writes=false,call=false;
   for(auto *block:region) {
    if(block!=head)for(auto *predecessor:predecessors(block))if(!visited.contains(predecessor))valid=false;
    for(Instruction &instruction:*block) {
     writes |= isa<StoreInst>(instruction);
     for(User *user:instruction.users()) {
      auto *use=dyn_cast<Instruction>(user);if(!use || !visited.contains(use->getParent()))valid=false;
     }
     if(auto *site=dyn_cast<CallBase>(&instruction)) {
      if(site->cannotDuplicate() || site->isConvergent() || isa<InvokeInst>(site) || isa<CallBrInst>(site))valid=false;
      if(auto *target=site->getCalledFunction();target && !target->isIntrinsic())call=true;
     }
    }
   }
   // A real call retains the distinct emitted suffix via LLVM's ordinary
   // nomerge attribute. No instruction or runtime call is added for that.
   if(!valid || !writes || !call)continue;
   for(auto *predecessor:incoming) {
    ValueToValueMapTy values;SmallVector<BasicBlock *,16> copies;
    for(auto *block:region) {
     auto *copy=CloneBasicBlock(block,values,".pointer.path",&function);
     values[block]=copy;copies.push_back(copy);
    }
    for(auto *copy:copies)for(Instruction &instruction:*copy)
     RemapInstruction(&instruction,values,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);
    auto *entry=cast<BasicBlock>(values[head]);
    for(PHINode &phi:head->phis()) {
     auto *copy=cast<PHINode>(values[&phi]);Value *value=phi.getIncomingValueForBlock(predecessor);
     // Every head operand is defined before entry into this suffix.
     copy->replaceAllUsesWith(value);copy->eraseFromParent();
    }
    for(auto *copy:copies)for(Instruction &instruction:*copy)
     if(auto *site=dyn_cast<CallBase>(&instruction))
      if(auto *target=site->getCalledFunction();target && !target->isIntrinsic())site->addFnAttr(Attribute::NoMerge);
    SmallVector<MDNode *,4> scopes;identifyNoAliasScopesToClone(region,scopes);
    cloneAndAdaptNoAliasScopes(scopes,copies,module.getContext(),"pointer.path");
    auto *term=predecessor->getTerminator();
    for(unsigned i=0;i<term->getNumSuccessors();++i)if(term->getSuccessor(i)==head)term->setSuccessor(i,entry);
   }
   for(auto *block:region) {removed.insert(block);block->dropAllReferences();}
   for(auto *block:region)block->eraseFromParent();
   ++count;changed=true;
  }
  if(changed)function.addFnAttr("ebpfos.pointer.write.paths");
 }
 return count;
}
}
