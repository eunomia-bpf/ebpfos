// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_import_names.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <map>
#include <set>
#include <vector>

namespace ebpfos {
// Exact local numeric-iterator state at a new failure edge. Never release a
// source object, an escaped stack cell, or an iterator whose state differs
// across incoming paths. The ordinary verifier checks every emitted destroy.
class CheckedLoopIteratorState {
  using Cell=std::pair<llvm::AllocaInst *,int64_t>;
  using Live=std::set<unsigned>;
  struct State {Live may,must;bool reached=false;};
  llvm::SmallVector<Cell,8> cells;
  llvm::DenseMap<llvm::BasicBlock *,State> outgoing;
  llvm::Function *destroy=nullptr;
  bool valid=true;

  static llvm::StringRef operation(const llvm::CallBase &call) {
    auto *callee=call.getCalledFunction();
    return callee && callee->isDeclaration() && callee->getSection()==".ksyms" ?
        nativeEssentialName(callee->getName()) : llvm::StringRef();
  }
  static bool iteratorCall(llvm::StringRef name) {
    return name=="bpf_iter_num_new" || name=="bpf_iter_num_next" ||
           name=="bpf_iter_num_destroy";
  }
  static std::optional<Cell> cell(llvm::Value *value,const llvm::DataLayout &layout) {
    int64_t offset=0;
    auto *root=llvm::dyn_cast<llvm::AllocaInst>(
        llvm::GetPointerBaseWithConstantOffset(value,offset,layout));
    if(!root || !root->isStaticAlloca() || root->getAddressSpace() ||
       root->getAlign()<llvm::Align(8) || offset<0 || offset%8)return std::nullopt;
    auto size=root->getAllocationSize(layout);
    if(!size || size->isScalable() || uint64_t(offset)>size->getFixedValue() ||
       size->getFixedValue()-uint64_t(offset)<8)return std::nullopt;
    return Cell{root,offset};
  }
  static bool privateStorage(llvm::Value *root) {
    llvm::SmallVector<llvm::Value *,8> pending{root};
    llvm::SmallPtrSet<llvm::Value *,16> seen;
    while(!pending.empty()) {
      auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      for(llvm::Use &use:value->uses()) {
        auto *user=use.getUser();
        if(llvm::isa<llvm::GetElementPtrInst>(user) || llvm::isa<llvm::BitCastInst>(user)) {
          if(use.getOperandNo()!=0)return false;
          pending.push_back(user);continue;
        }
        // Lifetime markers describe stack reuse; they neither expose the
        // address nor read/write the iterator. The verifier still checks its
        // initialized storage and every destroy on the added failure edge.
        if(llvm::isa<llvm::DbgInfoIntrinsic>(user) ||
           llvm::isa<llvm::LifetimeIntrinsic>(user))continue;
        auto *call=llvm::dyn_cast<llvm::CallBase>(user);
        if(!call || !iteratorCall(operation(*call)) || !call->isArgOperand(&use) ||
           call->getArgOperandNo(&use)!=0)return false;
      }
    }
    return true;
  }
public:
  explicit CheckedLoopIteratorState(llvm::Function &function) {
    using namespace llvm;
    auto &layout=function.getParent()->getDataLayout();
    DenseMap<Instruction *,std::pair<unsigned,bool>> changes;
    for(Instruction &instruction:instructions(function)) {
      auto *call=dyn_cast<CallBase>(&instruction);
      auto name=call ? operation(*call) : StringRef();
      if(!iteratorCall(name))continue;
      auto *type=call->getFunctionType();
      bool signature=name=="bpf_iter_num_new" ?
          type->getNumParams()==3 && type->getReturnType()->isIntegerTy(32) &&
          type->getParamType(1)->isIntegerTy(32) && type->getParamType(2)->isIntegerTy(32) :
          type->getNumParams()==1 && (name=="bpf_iter_num_next" ?
          type->getReturnType()->isPointerTy() : type->getReturnType()->isVoidTy());
      if(!signature || type->isVarArg() || !type->getParamType(0)->isPointerTy() ||
          call->arg_size()!=type->getNumParams()) {valid=false;return;}
      auto object=cell(call->getArgOperand(0),layout);
      if(!object || !privateStorage(object->first)) {valid=false;return;}
      unsigned index=0;
      while(index<cells.size() && cells[index]!=*object)++index;
      if(index==cells.size())cells.push_back(*object);
      // Distinct cells cannot overlap (all starts are eight-byte aligned).
      if(name=="bpf_iter_num_next")continue;
      if(name=="bpf_iter_num_destroy")destroy=call->getCalledFunction();
      changes[call]={index,name=="bpf_iter_num_new"};
    }
    if(cells.empty())return;
    if(!destroy)for(Function &callee:*function.getParent()) {
      auto *type=callee.getFunctionType();
      if(callee.isDeclaration() && callee.getSection()==".ksyms" &&
          nativeEssentialName(callee.getName())=="bpf_iter_num_destroy" &&
          !type->isVarArg() && type->getNumParams()==1 &&
          type->getParamType(0)->isPointerTy() && type->getReturnType()->isVoidTy()) {
        destroy=&callee;break;
      }
    }
    if(!destroy) {valid=false;return;}
    DenseMap<BasicBlock *,State> incoming;
    incoming[&function.getEntryBlock()].reached=true;
    SmallVector<BasicBlock *,16> pending{&function.getEntryBlock()};
    while(!pending.empty()) {
      auto *block=pending.pop_back_val();State next=incoming[block];
      for(Instruction &instruction:*block) {
        auto found=changes.find(&instruction);if(found==changes.end())continue;
        auto [index,created]=found->second;
        if(created) {next.may.insert(index);next.must.insert(index);}
        else {next.may.erase(index);next.must.erase(index);}
      }
      outgoing[block]=next;
      for(BasicBlock *successor:successors(block)) {
        State merged=incoming[successor];
        if(!merged.reached)merged=next;
        else {
          merged.may.insert(next.may.begin(),next.may.end());
          for(auto it=merged.must.begin();it!=merged.must.end();)
            if(!next.must.count(*it))it=merged.must.erase(it);else ++it;
        }
        auto &old=incoming[successor];
        if(!old.reached || old.may!=merged.may || old.must!=merged.must) {
          old=std::move(merged);pending.push_back(successor);
        }
      }
    }
  }
  bool knownAt(llvm::BasicBlock *block) const {
    if(!valid)return false;
    if(cells.empty())return true;
    auto state=outgoing.find(block);
    return state!=outgoing.end() && state->second.reached &&
           state->second.may==state->second.must;
  }
  std::vector<unsigned> cleanupKey(llvm::BasicBlock *block) const {
    assert(knownAt(block));
    if(cells.empty())return {};
    const auto &live=outgoing.find(block)->second.must;
    return {live.begin(),live.end()};
  }
  void emitCleanup(llvm::IRBuilder<> &builder,llvm::BasicBlock *block) const {
    assert(knownAt(block));
    if(cells.empty())return;
    const auto &live=outgoing.find(block)->second.must;
    for(auto it=live.rbegin();it!=live.rend();++it) {
      auto [root,offset]=cells[*it];
      auto *address=builder.CreateConstGEP1_64(builder.getInt8Ty(),root,offset);
      builder.CreateCall(destroy,{address});
    }
  }
};
} // namespace ebpfos
