// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Source read/write and frame queries shared by differential admission.
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Analysis/CaptureTracking.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include <deque>
#include <vector>

namespace ebpfos::effects::differential {
using namespace llvm;
inline bool ignored(const Instruction &instruction) {
  if (isa<DbgInfoIntrinsic>(instruction))return true;
  auto *call=dyn_cast<IntrinsicInst>(&instruction);
  return call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end);
}
inline bool observesMemory(const Instruction *instruction) {
  if(instruction->mayReadFromMemory() || isa<FenceInst>(instruction))return true;
  if(auto *call=dyn_cast<CallBase>(instruction)) {
    if(call->isInlineAsm())return true;
    if(auto *target=call->getCalledFunction();target && target->getIntrinsicID()==Intrinsic::read_register)return true;
  }
  if(auto *store=dyn_cast<StoreInst>(instruction)) {
    if(store->isAtomic() || store->isVolatile() || store->getValueOperand()->getType()->isPointerTy())return true;
    SmallPtrSet<const Value *,32> seen;std::vector<const Value *> todo{store->getValueOperand()};
    while(!todo.empty()) {
      auto *value=todo.back();todo.pop_back();if(!seen.insert(value).second)continue;
      if(auto *operation=dyn_cast<Operator>(value)) {
        if(operation->getOpcode()==Instruction::PtrToInt)return true;
        for(auto &operand:operation->operands())todo.push_back(operand);
      }
    }
  }
  if(auto *returned=dyn_cast<ReturnInst>(instruction))if(auto *value=returned->getReturnValue())return !value->getType()->isIntegerTy();
  return false;
}
// Source definitions can prove that a call does not read or modify caller
// storage even when its frontend IR lacks inferred memory attributes. This
// only removes impossible dependencies; the existing resolver still checks
// every affected call, argument, field and protocol operation.
struct SourceMemory {
  enum : unsigned { Read=1,Write=2,Frame=4 };
  DenseMap<const Function *,unsigned> effects;
  static bool available(const Function *function) {
    return function && !function->isDeclarationForLinker() && !function->isInterposable() &&
      (function->isDSOLocal() || function->hasLocalLinkage());
  }
  static unsigned opaque(const CallBase &call) {
    if(call.isInlineAsm())return Read|Write|Frame;
    auto *target=call.getCalledFunction();
    if(!target || !target->isIntrinsic())return Read|Write;
    switch(target->getIntrinsicID()) {
      case Intrinsic::read_register:case Intrinsic::write_register:
      case Intrinsic::frameaddress:case Intrinsic::returnaddress:case Intrinsic::addressofreturnaddress:
      case Intrinsic::localaddress:case Intrinsic::localescape:case Intrinsic::localrecover:case Intrinsic::stackprotector:
      case Intrinsic::stacksave:case Intrinsic::stackrestore:return Read|Write|Frame;
      default:break;
    }
    if(call.mayHaveSideEffects())return Read|Write;
    return (call.mayReadFromMemory()?Read:0)|(call.mayWriteToMemory()?Write:0);
  }
  explicit SourceMemory(Module &module) {
    DenseMap<const Function *,SmallVector<const Function *,4>> callers;
    std::deque<const Function *> pending;
    for(auto &function:module)if(available(&function)) {
      unsigned bits=0;DenseMap<const AllocaInst *,bool> allocations;
      auto local=[&](const Value *pointer) {
        auto *allocation=dyn_cast<AllocaInst>(getUnderlyingObject(pointer));if(!allocation)return false;
        auto found=allocations.find(allocation);
        if(found==allocations.end())found=allocations.try_emplace(allocation,!PointerMayBeCaptured(allocation,true,true)).first;
        return found->second;
      };
      for(auto &instruction:instructions(function)) {
        if(ignored(instruction))continue;
        if(auto *allocation=dyn_cast<AllocaInst>(&instruction))if(!local(allocation))bits|=Frame;
        if(auto *call=dyn_cast<CallBase>(&instruction)) {
          auto *target=call->getCalledFunction();
          if(!call->isInlineAsm() && available(target) && !target->isIntrinsic())callers[target].push_back(&function);
          else bits|=opaque(*call);
        } else if(auto *load=dyn_cast<LoadInst>(&instruction)) {
          if(load->isAtomic() || load->isVolatile() || !local(load->getPointerOperand()))bits|=Read;
        } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
          if(store->isAtomic() || store->isVolatile() || !local(store->getPointerOperand()))bits|=Write;
        } else if(isa<FenceInst>(instruction))bits|=Read|Write;
        else bits|=(instruction.mayReadFromMemory()?Read:0)|(instruction.mayWriteToMemory()?Write:0);
      }
      effects[&function]=bits;if(bits)pending.push_back(&function);
    }
    // A monotone call-graph fixed point handles recursive and mutually
    // recursive definitions without treating an unfinished visit as pure.
    while(!pending.empty()) {
      auto *function=pending.front();pending.pop_front();
      for(auto *caller:callers[function]) {
        unsigned combined=effects[caller]|effects[function];
        if(combined!=effects[caller]) {effects[caller]=combined;pending.push_back(caller);}
      }
    }
  }
  unsigned behavior(const CallBase &call) const {
    auto *target=call.getCalledFunction();
    return !call.isInlineAsm() && available(target) && !target->isIntrinsic()?effects.lookup(target):opaque(call);
  }
  bool writes(const Instruction *instruction) const {
    if(auto *call=dyn_cast<CallBase>(instruction))return behavior(*call)&Write;
    return instruction->mayWriteToMemory();
  }
  bool observes(const Instruction *instruction) const {
    if(auto *call=dyn_cast<CallBase>(instruction))return behavior(*call)&(Read|Frame);
    return observesMemory(instruction);
  }
};

} // namespace ebpfos::effects::differential
