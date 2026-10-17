// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Transforms/Utils/LoopPeel.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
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
   if(!phi.getType()->isPointerTy() || phi.getType()->getPointerAddressSpace() || phi.getNumIncomingValues()<2)continue;
   bool loaded=false,object=false;
   for(Value *value:phi.incoming_values()) {
    SmallVector<const Value *, 4> origins; getUnderlyingObjects(value,origins);
    for(const Value *origin:origins) loaded |= isa<LoadInst>(origin);
    auto *base=getUnderlyingObject(value);object |= isa<Argument>(base) || isa<GlobalVariable>(base);
   }
   if(loaded && object) {heads.push_back(&block);break;}
  }
  bool changed=false;
  for(BasicBlock *head:heads) {
   if(removed.contains(head))continue;
   SmallVector<BasicBlock *,2> incoming(predecessors(head));
   bool validIncoming=true;SmallPtrSet<BasicBlock *,8> unique;
   for(auto *block:incoming)if(!unique.insert(block).second)validIncoming=false;
   if(!validIncoming)continue;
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
    for(auto *copy:copies)for(PHINode &phi:copy->phis())
     for(int i=int(phi.getNumIncomingValues())-1;i>=0;--i)
      if(!llvm::is_contained(copies,phi.getIncomingBlock(i)))phi.removeIncomingValue(i,false);
    for(auto *copy:copies)for(Instruction &instruction:*copy)
     if(auto *site=dyn_cast<CallBase>(&instruction))
      if(auto *target=site->getCalledFunction();target && !target->isIntrinsic())site->addFnAttr(Attribute::NoMerge);
    SmallVector<MDNode *,4> scopes;identifyNoAliasScopesToClone(region,scopes);
    cloneAndAdaptNoAliasScopes(scopes,copies,module.getContext(),"pointer.path");
    auto *term=predecessor->getTerminator();
    for(unsigned i=0;i<term->getNumSuccessors();++i)if(term->getSuccessor(i)==head)term->setSuccessor(i,entry);
   }
   // A shared tail still belongs to predecessors outside this write region.
   // Its copies contain only cloned predecessors; retain the original tail
   // for the other source paths and remove only its now-dead incoming edges.
   SmallPtrSet<BasicBlock *,16> keep;
   std::function<void(BasicBlock *)> retain=[&](BasicBlock *block) {
    if(!keep.insert(block).second)return;
    for(auto *next:successors(block))retain(next);
   };
   for(auto *block:region)if(block!=head)
    for(auto *predecessor:predecessors(block))if(!visited.contains(predecessor))retain(block);
   for(auto *block:region)if(keep.contains(block))for(PHINode &phi:block->phis())
    for(int i=int(phi.getNumIncomingValues())-1;i>=0;--i)
     if(visited.contains(phi.getIncomingBlock(i)) && !keep.contains(phi.getIncomingBlock(i)))
      phi.removeIncomingValue(i,false);
   for(auto *block:region)if(!keep.contains(block)) {removed.insert(block);block->dropAllReferences();}
   for(auto *block:region)if(!keep.contains(block))block->eraseFromParent();
   ++count;changed=true;
  }
  if(changed)function.addFnAttr("ebpfos.pointer.write.paths");
 }
 return count;
}
}

namespace component_link {
// A list walk can start with an embedded head and continue with separately
// allocated nodes. Keep the first iteration explicit so later pointer writes
// do not merge those allocations at one emitted store. This is ordinary LLVM
// loop peeling: no pointer replacement, new fact, loop bound or state frame.
inline unsigned retainLoopPointerWritePaths(llvm::Module &module) {
 using namespace llvm;unsigned count=0;
 for(Function &function:module) {
  if(function.isDeclaration())continue;
  bool repeat=true;
  while(repeat) {
   repeat=false;DominatorTree dt(function);LoopInfo li(dt);
   AssumptionCache ac(function);
   TargetLibraryInfoImpl impl(Triple(module.getTargetTriple()));TargetLibraryInfo tli(impl);
   ScalarEvolution se(function,tli,ac,dt,li);
   for(Loop *loop:li.getLoopsInPreorder()) {
    auto *entry=loop->getLoopPredecessor(),*latch=loop->getLoopLatch();
    if(!entry || !latch || !loop->getSubLoops().empty())continue;
    bool valid=true;
    for(auto *block:loop->blocks()) {
     if(block->hasAddressTaken() || block->isEHPad())valid=false;
     auto *term=block->getTerminator();
     if(!isa<BranchInst>(term))valid=false;
     for(Instruction &instruction:*block)if(auto *call=dyn_cast<CallBase>(&instruction))
      if(call->cannotDuplicate() || call->isConvergent() || isa<InvokeInst>(call) || isa<CallBrInst>(call) ||
         call->getMetadata("ebpfos.compiler.rcu"))valid=false;
    }
    if(!valid)continue;
    bool wanted=false;
    for(PHINode &phi:loop->getHeader()->phis()) {
     if(!phi.getType()->isPointerTy() || phi.getType()->getPointerAddressSpace() || phi.getNumIncomingValues()!=2)continue;
     Value *seed=phi.getIncomingValueForBlock(entry),*step=phi.getIncomingValueForBlock(latch);
     auto *load=dyn_cast_or_null<LoadInst>(step);
     if(!seed || !load || getUnderlyingObject(load->getPointerOperand())!=&phi)continue;
     auto *base=getUnderlyingObject(seed);
     if(!isa<Argument>(base) && !isa<GlobalVariable>(base))continue;
     SmallVector<Value *,16> work{&phi};SmallPtrSet<Value *,16> seen;
     while(!work.empty()) {
      Value *value=work.pop_back_val();if(!seen.insert(value).second)continue;
      for(User *user:value->users())if(auto *use=dyn_cast<Instruction>(user)) {
       if(isa<StoreInst>(use) && !loop->contains(use->getParent()))wanted=true;
       if(isa<PHINode>(use) || isa<GetElementPtrInst>(use) || isa<BitCastInst>(use))work.push_back(use);
      }
     }
    }
    if(!wanted)continue;
    // LLVM's peeling utility needs loop-simplify form and LCSSA, including
    // exit PHIs for values used by the original terminal store paths.
    bool changed=simplifyLoop(loop,&dt,&li,&se,&ac,nullptr,false);
    changed |= formLCSSARecursively(*loop,dt,&li,&se);
    bool peeled=false;
    if(canPeel(loop)) {
     ValueToValueMapTy values;
     peeled=peelLoop(loop,1,&li,&se,dt,&ac,true,values);
    }
    if(changed || peeled)++count;
    if(peeled) {
     function.removeFnAttr("ebpfos.pointer.write.paths");
     repeat=true;
    }
    // Rebuild analyses after a changed CFG. A peeled walk now starts with
    // the original loaded node, so it cannot match the object-seed rule again.
    if(changed || peeled)break;
   }
  }
 }
 return count;
}
}
