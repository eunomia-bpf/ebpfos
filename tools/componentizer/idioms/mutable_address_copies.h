// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "record_representation_transfers.h"
#include "numeric_pointer_reads.h"
#include "literal_pointer_storage.h"
#include "pointer_representation_stores.h"

namespace ebpfos {
inline bool scalarSourceSpan(llvm::DIType *,uint64_t,uint64_t);
// Constructors can link several caller-owned records without reading through
// any saved link. Prove their complete address-use graph together: recursive
// calls to the single-argument writer proof would justify each side by the
// other. Each record keeps its own source layout and required byte extent.
// Saving an address does not transfer ownership or grant pointee authority.
inline bool mutableAddressCopy(llvm::Value &origin) {
  using namespace llvm;
  auto *owner=dyn_cast<Instruction>(&origin);
  auto *argument=dyn_cast<Argument>(&origin);
  auto *function=argument ? argument->getParent() : owner ? owner->getFunction() : nullptr;
  if(!function)return false;
  const auto &layout=function->getParent()->getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return false;
  auto rootOf=[&](Value *value,int64_t &offset)->Argument * {
    if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return nullptr;
    auto *root=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(value,offset,layout));
    auto *record=root && root->getParent()==function ? representationSourceRecord(root,false) : nullptr;
    return record && offset>=0 && uint64_t(offset)<record->getSizeInBits()/8 ? root : nullptr;
  };
  int64_t offset=0;auto *initial=rootOf(&origin,offset);
  if(!initial)return false;
  SmallVector<Value *,16> pending{initial};SmallPtrSet<Value *,32> seen;
  SmallPtrSet<Argument *,8> roots{initial};bool copied=false;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    int64_t at=0;auto *root=rootOf(value,at);if(!root)return false;
    auto *record=representationSourceRecord(root,false);
    for(Use &use:value->uses()) {
      auto *user=use.getUser();if(isa<DbgVariableIntrinsic>(user))continue;
      if(isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)) {
        int64_t next=0;
        if(rootOf(cast<Value>(user),next)!=root)return false;
        pending.push_back(cast<Value>(user));continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user);store && &use==&store->getOperandUse(0)) {
        int64_t destinationOffset=0;
        auto *destination=rootOf(store->getPointerOperand(),destinationOffset);
        if(!destination || store->isAtomic() || !pointerRepresentationStore(*store))return false;
        if(roots.insert(destination).second)pending.push_back(destination);
        copied|=destination!=root;continue;
      }
      auto *load=dyn_cast<LoadInst>(user);auto *store=dyn_cast<StoreInst>(user);
      auto *rmw=dyn_cast<AtomicRMWInst>(user);auto *cmp=dyn_cast<AtomicCmpXchgInst>(user);
      Value *address=load ? load->getPointerOperand() : store ? store->getPointerOperand() :
          rmw ? rmw->getPointerOperand() : cmp ? cmp->getPointerOperand() : nullptr;
      Type *type=load ? load->getType() : store ? store->getValueOperand()->getType() :
          rmw ? rmw->getValOperand()->getType() : cmp ? cmp->getNewValOperand()->getType() : nullptr;
      if(address!=value || !type || (!type->isIntegerTy() && !type->isPointerTy()))return false;
      auto size=layout.getTypeStoreSize(type);if(size.isScalable())return false;
      uint64_t bytes=size.getFixedValue();
      if(type->isIntegerTy() && scalarSourceSpan(record,at,bytes))continue;
      if(!type->isPointerTy() || type->getPointerAddressSpace() || bytes!=8 ||
          !pointerSourceSpan(record,at,8,8))return false;
      if(load && !load->isAtomic() && numericPointerRead(*load))continue;
      if(!store || store->isAtomic())return false;
      Value *saved=store->getValueOperand();int64_t sourceOffset=0;
      if(auto *source=rootOf(saved,sourceOffset)) {
        if(roots.insert(source).second)pending.push_back(source);
        copied|=source!=root;continue;
      }
      if(!literalPointerStorage(*saved) && !loadedPointerRepresentation(*saved))return false;
    }
  }
  return copied;
}
} // namespace ebpfos
