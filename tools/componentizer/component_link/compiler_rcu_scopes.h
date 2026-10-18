// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_set/call_witness.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"

namespace component_link {
// Identify only the scopes this compiler added around source atomic regions.
// The marker supplies no pointer fact or verifier permission.
inline void markCompilerRcu(llvm::CallInst &call,llvm::MDNode *scope,bool acquire) {
  auto &context=call.getContext();
  call.setMetadata("ebpfos.compiler.rcu",llvm::MDNode::get(context,{
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(
          llvm::Type::getInt1Ty(context),acquire)),scope}));
}

// A later bounds/NULL check can introduce a terminal edge after RCU scopes
// were constructed. Close the added scope on that edge only when every
// incoming path agrees on its exact identity. Source scopes, nested scopes,
// inconsistent joins and malformed calls remain for the verifier to refuse.
inline bool closeCompilerRcuBeforeTerminal(llvm::IRBuilder<> &builder) {
  using namespace llvm;
  auto *at=builder.GetInsertBlock();
  if(!at || !at->getParent()->hasFnAttribute("ebpfos.atomic.rcu.regions"))return false;
  auto &function=*at->getParent();
  auto exact=[](Function *callee,StringRef name) {
    return callee && callee->getName()==name && callee->isDeclaration() &&
        callee->getSection()==".ksyms" && !callee->isVarArg() &&
        callee->getCallingConv()==CallingConv::C && callee->arg_empty() &&
        callee->getReturnType()->isVoidTy();
  };
  auto *unlock=function.getParent()->getFunction("bpf_rcu_read_unlock");
  if(!exact(unlock,"bpf_rcu_read_unlock"))return false;
  struct State {
    bool seen=false,invalid=false;MDNode *scope=nullptr;
    bool operator==(const State &other)const {
      return seen==other.seen && invalid==other.invalid && scope==other.scope;
    }
  };
  auto join=[](State left,State right) {
    if(!left.seen)return right;if(!right.seen)return left;
    if(left.invalid || right.invalid || left.scope!=right.scope)
      return State{true,true,nullptr};
    return left;
  };
  DenseMap<BasicBlock *,State> incoming;
  incoming[&function.getEntryBlock()]={true,false,nullptr};
  SmallVector<BasicBlock *,16> pending{&function.getEntryBlock()};
  State target;
  Instruction *point=builder.GetInsertPoint()==at->end() ? nullptr : &*builder.GetInsertPoint();
  while(!pending.empty()) {
    auto *block=pending.pop_back_val();State state=incoming.lookup(block);
    for(Instruction &instruction:*block) {
      if(block==at && &instruction==point)target=state;
      auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
      auto *callee=call->getCalledFunction();
      auto *marker=call->getMetadata("ebpfos.compiler.rcu");
      bool acquire=callee && callee->getName()=="bpf_rcu_read_lock";
      bool release=callee && callee->getName()=="bpf_rcu_read_unlock";
      if(!marker && !acquire && !release)continue;
      auto *direction=marker && marker->getNumOperands()==2 ?
          mdconst::dyn_extract<ConstantInt>(marker->getOperand(0)):nullptr;
      auto *scope=marker && marker->getNumOperands()==2 ?
          dyn_cast<MDNode>(marker->getOperand(1)):nullptr;
      if(state.invalid || !isa<CallInst>(call) || !direction || !direction->getType()->isIntegerTy(1) ||
          !scope || !scope->isDistinct() || scope->getNumOperands() ||
          (!acquire && !release) || !exact(callee,callee->getName()) ||
          call->getFunctionType()!=callee->getFunctionType() ||
          call->getCallingConv()!=CallingConv::C || call->hasOperandBundles() ||
          direction->isOne()!=acquire ||
          (acquire ? state.scope!=nullptr : state.scope!=scope))
        state={true,true,nullptr};
      else state.scope=acquire ? scope : nullptr;
    }
    if(block==at && !point)target=state;
    if(!block->getTerminator())continue;
    for(BasicBlock *next:successors(block)) {
      State previous=incoming.lookup(next),updated=join(previous,state);
      if(!(previous==updated)) {incoming[next]=updated;pending.push_back(next);}
    }
  }
  if(!target.seen || target.invalid || !target.scope)return false;
  auto *call=builder.CreateCall(unlock);
  // Retained imports already carry the checked zero-argument stock ABI on
  // their declaration. Preserve it on the new edge as well: dependency
  // discovery must not turn this ordinary stock call into outside BPF support.
  if(auto *record=unlock->getMetadata("ebpfos.native.entry");
      ebpfos::native_set::nativeCallKey(record))
    ebpfos::native_set::markNativeCall(*call,record);
  markCompilerRcu(*call,target.scope,false);
  return true;
}
} // namespace component_link
