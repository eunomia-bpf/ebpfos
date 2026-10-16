// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// A full pointer spill into a private argument frame is not publication into
// a kernel object. Follow the frame's addresses, including frames stored in
// other local frames, and require that only checked native calls consume them.
// IR reloads keep the ordinary use proof: this walk supplies no facts about a
// reloaded pointer. The emitted untrusted object contract and native calls
// still check each actual pointer, access, write and lifetime.
inline bool privatePointerArgumentSpill(llvm::StoreInst &spill) {
  using namespace llvm;
  const auto &layout=spill.getModule()->getDataLayout();
  if(spill.isAtomic() || !spill.getValueOperand()->getType()->isPointerTy() ||
      spill.getValueOperand()->getType()->getPointerAddressSpace() ||
      layout.getPointerSize(0)!=8)return false;
  auto slot=[&](Value *address)->AllocaInst * {
    if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())return nullptr;
    int64_t offset=0;
    auto *allocation=dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(address,offset,layout));
    auto *count=allocation ? dyn_cast<ConstantInt>(allocation->getArraySize()):nullptr;
    if(!allocation || allocation->getFunction()!=spill.getFunction() ||
        allocation->getAddressSpace() || !count || !count->isOne() || offset<0)return nullptr;
    Type *type=allocation->getAllocatedType();uint64_t at=offset;
    while(true) {
      if(type->isPointerTy())return !at && !type->getPointerAddressSpace() ? allocation:nullptr;
      if(auto *record=dyn_cast<StructType>(type)) {
        if(record->isOpaque() || !record->isSized())return nullptr;
        auto *shape=layout.getStructLayout(record);
        if(at>=shape->getSizeInBytes())return nullptr;
        unsigned member=shape->getElementContainingOffset(at);
        at-=shape->getElementOffset(member);type=record->getElementType(member);
      } else if(auto *array=dyn_cast<ArrayType>(type)) {
        auto width=layout.getTypeAllocSize(array->getElementType());
        if(width.isScalable() || !width.getFixedValue() ||
            at/width.getFixedValue()>=array->getNumElements())return nullptr;
        at%=width.getFixedValue();type=array->getElementType();
      } else return nullptr;
    }
  };
  auto *root=slot(spill.getPointerOperand());if(!root)return false;
  SmallVector<Value *,16> pending{root};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(Use &use:value->uses()) {
      auto *user=use.getUser();
      if(isa<DbgInfoIntrinsic>(user) || isa<LifetimeIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value)return false;
        pending.push_back(gep);continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return false;
        pending.push_back(cast);continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->isAtomic())return false;
        if(store->getValueOperand()==value) {
          auto *frame=slot(store->getPointerOperand());if(!frame)return false;
          pending.push_back(frame);
        }
        if(store->getPointerOperand()==value || store->getValueOperand()==value)continue;
        return false;
      }
      auto *call=dyn_cast<CallInst>(user);
      auto *callee=call ? call->getCalledFunction():nullptr;
      if(!callee || !call->isArgOperand(&use) || call->hasOperandBundles() ||
          call->isMustTailCall() || call->getFunctionType()!=callee->getFunctionType() ||
          !callee->isDeclaration() || callee->getSection()!=".ksyms" ||
          !callee->getMetadata("ebpfos.native.entry"))return false;
    }
  }
  return true;
}
} // namespace ebpfos
