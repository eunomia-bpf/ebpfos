// SPDX-License-Identifier: GPL-2.0-only
#pragma once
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

namespace ebpfos {
// A sequential normal-return value is only one construction obligation.
// It supplies no concurrent stability, publication, pointee or read contract.
struct PointerFieldResult {
  llvm::Value *value = nullptr;
  unsigned returns = 0;
};
inline PointerFieldResult pointerFieldResult(llvm::StoreInst &representative,
    llvm::DominatorTree &dominance) {
  using namespace llvm;
  auto &function = *representative.getFunction();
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
  DenseMap<BasicBlock *,State> outputs;
  bool changed;
  do {
    changed=false;
    for (BasicBlock &block:function) {
      State state;
      if (&block==&function.getEntryBlock())state={true,nullptr};
      else for (BasicBlock *predecessor:predecessors(&block))
        state=join(state,outputs.lookup(predecessor));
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
                   call && call->isInlineAsm()) {
          // An opaque instruction can write without an LLVM memory clobber.
          state.value=nullptr;
        } else if (instruction.mayWriteToMemory() &&
                   isModSet(aliases.getModRefInfo(&instruction,field)))
          state.value=nullptr;
      }
      if (!(outputs.lookup(&block)==state)) {
        outputs[&block]=state;changed=true;
      }
    }
  } while (changed); // Finite must-value lattice; no iteration/work cap.
  State result;unsigned returns=0;
  for (BasicBlock &block:function)if (isa<ReturnInst>(block.getTerminator())) {
    auto state=outputs.lookup(&block);
    if (state.reachable) {result=join(result,state);++returns;}
  }
  return {result.value,returns};
}
} // namespace ebpfos
