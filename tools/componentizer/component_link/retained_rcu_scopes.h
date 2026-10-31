// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "compiler_rcu_scopes.h"
#include "llvm/IR/InstIterator.h"
#include <optional>

namespace component_link {
// Earlier retained units identify compiler-added atomic scopes on the
// function, but lack per-call identities. Recover an identity only from a
// complete, single-lock CFG and the checked native acquire/release calls.
// Neither the function marker nor an adjacent RCU call establishes protection.
template<class NativeEffect>
inline unsigned recoverRetainedRcuScopes(llvm::Function &function,NativeEffect effect) {
  using namespace llvm;
  if(function.isDeclaration() || !function.hasFnAttribute("ebpfos.atomic.rcu.regions"))return 0;
  auto exact=[](CallInst &call,StringRef name) {
    auto *f=call.getCalledFunction();
    return f && f->getName()==name && f->isDeclaration() && f->getSection()==".ksyms" &&
        !f->isVarArg() && f->arg_empty() && f->getReturnType()->isVoidTy() &&
        f->getCallingConv()==CallingConv::C && call.getCallingConv()==CallingConv::C &&
        call.getFunctionType()==f->getFunctionType() && !call.hasOperandBundles();
  };
  bool found=false;
  for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction)) {
    if(call->getMetadata("ebpfos.compiler.rcu"))return 0; // mixed generations stay explicit
    auto *f=call->getCalledFunction();
    if(f && (f->getName()=="bpf_rcu_read_lock" || f->getName()=="bpf_rcu_read_unlock")) {
      found=true;if(!exact(*call,f->getName()))return 0;
    }
  }
  if(!found)return 0;
  struct State {
    CallInst *start=nullptr;Value *lock=nullptr;bool rcu=false,shared=false;
    bool operator==(const State &other)const {
      return start==other.start && lock==other.lock && rcu==other.rcu && shared==other.shared;
    }
  };
  DenseMap<BasicBlock *,State> incoming;
  incoming[&function.getEntryBlock()]={};
  SmallVector<BasicBlock *,16> pending{&function.getEntryBlock()};
  struct Marker {CallInst *call,*start;bool acquire;};
  SmallVector<Marker,16> markers;
  while(!pending.empty()) {
    auto *block=pending.pop_back_val();State state=incoming.lookup(block);
    for(auto &instruction:*block)if(auto *call=dyn_cast<CallInst>(&instruction)) {
      auto *f=call->getCalledFunction();
      bool acquire=f && f->getName()=="bpf_rcu_read_lock";
      bool release=f && f->getName()=="bpf_rcu_read_unlock";
      if(acquire || release) {
        auto *adjacent=dyn_cast_or_null<CallInst>(acquire ? call->getPrevNonDebugInstruction():call->getNextNonDebugInstruction());
        auto native=adjacent ? effect(*adjacent):std::nullopt;
        if(!native || native->acquire!=acquire || !state.start || state.lock!=native->lock || state.shared!=native->shared ||
            (acquire ? state.rcu || state.start!=adjacent : !state.rcu))return 0;
        markers.push_back({call,state.start,acquire});state.rcu=acquire;
      } else if(auto native=effect(*call)) {
        if(native->acquire) {
          if(state.start)return 0;
          state={call,native->lock,false,native->shared};
          auto *next=dyn_cast_or_null<CallInst>(call->getNextNonDebugInstruction());
          if(!next || !exact(*next,"bpf_rcu_read_lock"))return 0;
        } else {
          if(!state.start || state.lock!=native->lock || state.shared!=native->shared || state.rcu)return 0;
          auto *previous=dyn_cast_or_null<CallInst>(call->getPrevNonDebugInstruction());
          if(!previous || !exact(*previous,"bpf_rcu_read_unlock"))return 0;
          state={};
        }
      }
    }
    if(succ_empty(block) && state.start) {
      auto *end=block->getTerminator();
      auto *terminal=end ? dyn_cast_or_null<CallInst>(end->getPrevNonDebugInstruction()):nullptr;
      if(!isa_and_nonnull<UnreachableInst>(end) || !terminal || !terminal->doesNotReturn() || !state.rcu)return 0;
    }
    for(auto *next:successors(block)) {
      auto [where,fresh]=incoming.try_emplace(next,state);
      if(fresh)pending.push_back(next);else if(!(where->second==state))return 0;
    }
  }
  // Validate the entire graph before editing any marker. Dead/source scopes
  // remain unmarked and cannot be mistaken for a recovered compiler scope.
  DenseMap<CallInst *,MDNode *> identities;
  for(auto marker:markers) {
    auto *&identity=identities[marker.start];
    if(!identity)identity=MDNode::getDistinct(function.getContext(),{});
    markCompilerRcu(*marker.call,identity,marker.acquire);
  }
  return markers.size();
}

inline unsigned closeRetainedRcuTerminals(llvm::Function &function) {
  using namespace llvm;SmallVector<CallInst *,8> terminals;
  for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction))
    if(call->doesNotReturn() && isa_and_nonnull<UnreachableInst>(call->getNextNonDebugInstruction()))terminals.push_back(call);
  unsigned changed=0;
  for(auto *call:terminals) {
    IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
    changed+=closeCompilerRcuBeforeTerminal(builder);
  }
  return changed;
}
}
