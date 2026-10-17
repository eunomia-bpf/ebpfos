// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Analysis/AliasAnalysis.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/BasicAliasAnalysis.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/TargetParser/Triple.h"
#include "source_call_field_writes.h"
#include "source_normal_returns.h"

namespace ebpfos {
// A sequential normal-return value is only one construction obligation.
// It supplies no concurrent stability, publication, pointee or read contract.
// With returnedObject, only direct returns of that exact source root or
// root/NULL PHI edges are summarized. The root itself may still be nullable.
struct PointerFieldResult {
  llvm::Value *value = nullptr;
  unsigned returns = 0;
  llvm::SmallVector<llvm::Instruction *,4> contexts;
};
inline PointerFieldResult pointerFieldResult(llvm::StoreInst &representative,
    llvm::DominatorTree &dominance, llvm::Value *returnedObject = nullptr) {
  using namespace llvm;
  auto &function = *representative.getFunction();
  if(!sourceNormalReturnsClosed(function))return {};
  const auto &layout = function.getParent()->getDataLayout();
  TargetLibraryInfoImpl libraryImpl(Triple(function.getParent()->getTargetTriple()));
  TargetLibraryInfo library(libraryImpl);
  AssumptionCache assumptions(function);
  BasicAAResult basic(layout,function,library,assumptions,&dominance);
  AAResults aliases(library);aliases.addAAResult(basic);
  // Do not import TBAA or scoped alias metadata: kernel fields can also be
  // written through integer/byte views. Exact offsets and source noalias
  // contracts remain ordinary LLVM facts, not a type-based disjointness guess.
  MemoryLocation field(representative.getPointerOperand(),
      LocationSize::precise(layout.getPointerSize(0)));
  struct State {
    bool reachable = false;
    Value *value = nullptr; // nullptr means no single established value.
    bool operator==(const State &other) const {
      return reachable==other.reachable && value==other.value;
    }
  };
  auto join=[](State left,State right) {
    if (!left.reachable)return right;
    if (!right.reachable)return left;
    return State{true,left.value==right.value ? left.value : nullptr};
  };
  auto transfer=[&](State state,BasicBlock &block) {
    // Re-entering a defining block can re-evaluate its SSA instruction.
    // A cell saved from an earlier iteration is not the new value bearing
    // the same SSA name. Arguments and constant addresses stay invariant.
    if (auto *definition=dyn_cast_or_null<Instruction>(state.value);
        definition && definition->getParent()==&block)state.value=nullptr;
    if (state.reachable)for (Instruction &instruction:block) {
      if (isa<DbgInfoIntrinsic>(instruction))continue;
      if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        MemoryLocation write=MemoryLocation::get(store);
        if (aliases.isNoAlias(write,field))continue;
        auto width=layout.getTypeStoreSize(store->getValueOperand()->getType());
        if (store->getValueOperand()->getType()->isPointerTy() &&
            !width.isScalable() && width.getFixedValue()==layout.getPointerSize(0) &&
            aliases.isMustAlias(write,field))state.value=store->getValueOperand();
        else state.value=nullptr; // Partial, integer or uncertain write.
      } else if (auto *call=dyn_cast<CallBase>(&instruction);
                 call) {
        // Inspect every source call, even when MemorySSA/AA or call attributes
        // describe it as read-only. Those attributes cannot close a writer.
        if(sourceCallMayWriteField(*call,field,aliases,layout))state.value=nullptr;
      } else if (instruction.mayWriteToMemory() &&
                 isModSet(aliases.getModRefInfo(&instruction,field))) {
        state.value=nullptr;
      }
    }
    return state;
  };
  DenseMap<BasicBlock *,State> outputs;
  bool changed;
  do {
    changed=false;
    for (BasicBlock &block:function) {
      State state;
      if (&block==&function.getEntryBlock())state={true,nullptr};
      else for (BasicBlock *predecessor:predecessors(&block))
        state=join(state,outputs.lookup(predecessor));
      state=transfer(state,block);
      if (!(outputs.lookup(&block)==state)) {
        outputs[&block]=state;changed=true;
      }
    }
  } while (changed); // Finite must-value lattice; no iteration/work cap.
  State result;unsigned returns=0;SmallVector<Instruction *,4> contexts;
  auto record=[&](State state,Instruction *context) {
    if (state.reachable) {result=join(result,state);++returns;contexts.push_back(context);}
  };
  for (BasicBlock &block:function)if (isa<ReturnInst>(block.getTerminator())) {
    auto *ret=cast<ReturnInst>(block.getTerminator());
    if (!returnedObject) {record(outputs.lookup(&block),ret);continue;}
    if (!dominance.isReachableFromEntry(&block))continue;
    // A failed constructor returning NULL supplies no returned object's
    // field postcondition. No allocation, lifetime, alias or publication
    // fact follows from selecting the successful source return edges.
    Value *value=ret->getReturnValue();
    if (isa_and_nonnull<ConstantPointerNull>(value))continue;
    if (value==returnedObject) {record(outputs.lookup(&block),ret);continue;}
    auto *phi=dyn_cast_or_null<PHINode>(value);
    if (!phi || phi->getParent()!=&block)return {};
    DenseMap<BasicBlock *,Value *> incoming;
    for (unsigned i=0;i<phi->getNumIncomingValues();++i) {
      Value *selected=phi->getIncomingValue(i);BasicBlock *pred=phi->getIncomingBlock(i);
      if (selected!=returnedObject && !isa<ConstantPointerNull>(selected))return {};
      auto found=incoming.find(pred);
      if (found!=incoming.end() && found->second!=selected)return {};
      incoming[pred]=selected;
    }
    for (auto [pred,selected]:incoming)if (selected==returnedObject) {
      auto state=transfer(outputs.lookup(pred),block);
      Instruction *context=pred->getTerminator();
      if (auto *definition=dyn_cast_or_null<Instruction>(state.value);
          definition && !dominance.dominates(definition,context))context=ret;
      record(state,context);
    }
  }
  return {result.value,returns,std::move(contexts)};
}
} // namespace ebpfos
