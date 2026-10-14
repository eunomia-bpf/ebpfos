// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/ArrayRef.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"

namespace ebpfos::returning_steps {
// A private scalar initialized and consumed in one block never crosses a cut.
// Preserve its volatile operations on the step's stack; unlike progress
// analysis this does not discard their effects or justify a source bound.
inline bool stepLocalScalar(llvm::AllocaInst &allocation) {
  using namespace llvm;
  auto *count=dyn_cast<ConstantInt>(allocation.getArraySize());
  auto *type=allocation.getAllocatedType();
  if(!allocation.isStaticAlloca() || allocation.getAddressSpace() ||
      allocation.getAlign().value()>8 || !count || !count->isOne() ||
      !type->isIntegerTy() || type->getIntegerBitWidth()>64)return false;
  BasicBlock *block=nullptr;
  for(User *user:allocation.users()) {
    if(isa<DbgInfoIntrinsic>(user))continue;
    if(auto *lifetime=dyn_cast<IntrinsicInst>(user);
        lifetime && (lifetime->getIntrinsicID()==Intrinsic::lifetime_start ||
                     lifetime->getIntrinsicID()==Intrinsic::lifetime_end))continue;
    Instruction *access=nullptr;
    if(auto *load=dyn_cast<LoadInst>(user);
        load && load->getPointerOperand()==&allocation && !load->isAtomic() &&
        load->getType()==type && load->getAlign().value()<=8)access=load;
    if(auto *store=dyn_cast<StoreInst>(user);
        store && store->getPointerOperand()==&allocation && !store->isAtomic() &&
        store->getValueOperand()->getType()==type && store->getAlign().value()<=8)access=store;
    if(!access || (block && block!=access->getParent()))return false;
    block=access->getParent();
  }
  if(!block)return false;
  bool initialized=false;
  for(Instruction &instruction:*block) {
    if(auto *store=dyn_cast<StoreInst>(&instruction);
        store && store->getPointerOperand()==&allocation)initialized=true;
    if(auto *load=dyn_cast<LoadInst>(&instruction);
        load && load->getPointerOperand()==&allocation && !initialized)return false;
  }
  return true;
}
// A scratch argument array whose complete lifetime fits in one basic block
// need not survive a loop cut. Check uses in both caller and callee: readonly
// and nocapture alone still permit observing the object's address.
inline bool stepLocalPacket(llvm::AllocaInst &allocation) {
  using namespace llvm;
  auto *array=dyn_cast<ArrayType>(allocation.getAllocatedType());
  auto *count=dyn_cast<ConstantInt>(allocation.getArraySize());
  if (!allocation.isStaticAlloca() || allocation.getAddressSpace() ||
      allocation.getAlign().value()>8 || !count || !count->isOne() ||
      !array || !array->getElementType()->isIntegerTy(64) ||
      !array->getNumElements() || array->getNumElements()>32) return false;
  uint64_t bytes=array->getNumElements()*8;
  IntrinsicInst *start=nullptr,*end=nullptr;
  CallInst *call=nullptr;
  SmallVector<StoreInst *,8> writes;
  SmallVector<GetElementPtrInst *,8> addresses;
  for (User *user:allocation.users()) {
    if (auto *lifetime=dyn_cast<IntrinsicInst>(user)) {
      auto id=lifetime->getIntrinsicID();
      if ((id!=Intrinsic::lifetime_start && id!=Intrinsic::lifetime_end) ||
          lifetime->arg_size()!=2) return false;
      auto *size=dyn_cast<ConstantInt>(lifetime->getArgOperand(0));
      if (!size || !size->equalsInt(bytes) ||
          lifetime->getArgOperand(1)!=&allocation) return false;
      if (lifetime->getIntrinsicID()==Intrinsic::lifetime_start && !start) start=lifetime;
      else if (lifetime->getIntrinsicID()==Intrinsic::lifetime_end && !end) end=lifetime;
      else return false;
    } else if (auto *site=dyn_cast<CallInst>(user)) {
      if (call) return false;
      call=site;
    } else if (auto *address=dyn_cast<GetElementPtrInst>(user)) {
      if (address->getPointerOperand()!=&allocation || address->getNumIndices()!=2 ||
          address->getSourceElementType()!=array)
        return false;
      auto index=address->idx_begin();
      auto *zero=dyn_cast<ConstantInt>(index->get());++index;
      auto *slot=dyn_cast<ConstantInt>(index->get());
      if (!zero || !zero->isZero() || !slot || slot->isNegative() ||
          slot->getValue().uge(array->getNumElements())) return false;
      addresses.push_back(address);
      for (User *use:address->users()) {
        auto *store=dyn_cast<StoreInst>(use);
        if (!store || store->getPointerOperand()!=address || store->isAtomic() ||
            store->isVolatile() || !store->getValueOperand()->getType()->isIntegerTy(64))
          return false;
        writes.push_back(store);
      }
    } else return false;
  }
  if (!start || !end || !call || start->getParent()!=call->getParent() ||
      end->getParent()!=call->getParent() || !start->comesBefore(call) ||
      !call->comesBefore(end) || call->isInlineAsm() || call->isMustTailCall() ||
      call->hasOperandBundles() || call->isConvergent()) return false;
  SmallVector<bool,8> initialized(array->getNumElements(),false);
  for (auto *address:addresses)
    if (address->getParent()!=call->getParent()) return false;
  for (auto *store:writes) {
    if (store->getParent()!=call->getParent() || !start->comesBefore(store) ||
        !store->comesBefore(call)) return false;
    auto *address=cast<GetElementPtrInst>(store->getPointerOperand());
    initialized[cast<ConstantInt>(address->getOperand(2))->getZExtValue()]=true;
  }
  if (!llvm::all_of(initialized,[](bool value){return value;})) return false;
  Function *callee=call->getCalledFunction();
  if (!callee || callee->isDeclaration() || callee->isInterposable() ||
      call->getFunctionType()!=callee->getFunctionType() ||
      call->getCallingConv()!=callee->getCallingConv()) return false;
  Argument *formal=nullptr;
  for (unsigned i=0;i<call->arg_size();++i) if (call->getArgOperand(i)==&allocation) {
    if (formal || !callee->hasParamAttribute(i,Attribute::NoCapture) ||
        !callee->hasParamAttribute(i,Attribute::ReadOnly)) return false;
    formal=callee->getArg(i);
  }
  if (!formal) return false;
  const auto &layout=allocation.getModule()->getDataLayout();
  SmallVector<std::pair<Value *,int64_t>,8> pending{{formal,0}};
  for (unsigned i=0;i<pending.size();++i) {
    auto [pointer,offset]=pending[i];
    for (User *user:pointer->users()) {
      if (isa<DbgInfoIntrinsic>(user)) continue;
      if (auto *address=dyn_cast<GetElementPtrInst>(user)) {
        APInt delta(64,0);
        if (!address->accumulateConstantOffset(layout,delta)) return false;
        __int128 sum=__int128(offset)+delta.getSExtValue();
        if (sum<0 || sum>=bytes) return false;
        pending.emplace_back(address,int64_t(sum));
      } else if (auto *read=dyn_cast<LoadInst>(user)) {
        auto *type=read->getType();
        if (read->getPointerOperand()!=pointer || read->isAtomic() || read->isVolatile() ||
            !type->isIntegerTy() || type->getIntegerBitWidth()>64 ||
            offset+layout.getTypeStoreSize(type).getFixedValue()>bytes) return false;
      } else if (auto *test=dyn_cast<ICmpInst>(user)) {
        if (pointer!=formal || !test->isEquality() ||
            (!isa<ConstantPointerNull>(test->getOperand(0)) &&
             !isa<ConstantPointerNull>(test->getOperand(1)))) return false;
      } else return false;
    }
  }
  return true;
}

// Source objects and their address observations belong to the initial path.
// A lifetime end is necessary, but does not by itself establish this: every
// address use must also be unreachable from every possible resume header.
inline bool prefixLocal(llvm::AllocaInst &allocation,
    llvm::ArrayRef<llvm::BasicBlock *> headers,
    const llvm::SmallPtrSetImpl<llvm::BasicBlock *> &resumed,
    llvm::DominatorTree &dominance,
    llvm::SmallPtrSetImpl<llvm::IntrinsicInst *> &preservedLifetimes) {
  using namespace llvm;
  if (!allocation.isStaticAlloca()) return false;
  SmallVector<Value *, 8> addresses{&allocation};
  SmallPtrSet<Value *, 16> seen;
  SmallVector<IntrinsicInst *, 4> ends;
  SmallVector<IntrinsicInst *, 4> lifetimes;
  for (unsigned i = 0; i < addresses.size(); ++i) {
    Value *address = addresses[i];
    if (!seen.insert(address).second) continue;
    for (User *user : address->users()) {
      if (isa<DbgInfoIntrinsic>(user)) continue;
      auto *inst = dyn_cast<Instruction>(user);
      if (!inst || resumed.contains(inst->getParent())) return false;
      if (auto *intrinsic = dyn_cast<IntrinsicInst>(inst);
          intrinsic && (intrinsic->getIntrinsicID() == Intrinsic::lifetime_start ||
                        intrinsic->getIntrinsicID() == Intrinsic::lifetime_end)) {
        lifetimes.push_back(intrinsic);
        if (intrinsic->getIntrinsicID() == Intrinsic::lifetime_end &&
            intrinsic->getArgOperand(1)->stripPointerCasts() == &allocation) {
          auto *bytes = dyn_cast<ConstantInt>(intrinsic->getArgOperand(0));
          const auto size = allocation.getModule()->getDataLayout().getTypeAllocSize(
              allocation.getAllocatedType());
          if (bytes && !size.isScalable() &&
              (bytes->isMinusOne() || bytes->equalsInt(size.getFixedValue()))) ends.push_back(intrinsic);
        }
      }
      if (inst->getType()->isPointerTy()) {
        // Only transparent address derivations establish the same object.
        // A returned pointer, pointer load, select or join is not such a use.
        if (!isa<GetElementPtrInst>(inst) && !isa<BitCastInst>(inst) &&
            !isa<AddrSpaceCastInst>(inst)) return false;
        addresses.push_back(inst);
      }
    }
  }
  for (BasicBlock *header : headers) {
    bool ended = false;
    for (IntrinsicInst *end : ends)
      ended |= dominance.dominates(end, &*header->getFirstInsertionPt());
    if (!ended) return false;
  }
  for (IntrinsicInst *lifetime : lifetimes) preservedLifetimes.insert(lifetime);
  return true;
}
} // namespace ebpfos::returning_steps
