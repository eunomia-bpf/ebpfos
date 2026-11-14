// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "record_representation_transfers.h"
#include "numeric_pointer_reads.h"
#include "literal_pointer_storage.h"
#include "pointer_representation_stores.h"
#include "../plan/asm_call_metadata.h"

namespace ebpfos {
inline bool scalarSourceSpan(llvm::DIType *,uint64_t,uint64_t);
inline bool scalarBitfieldStorageSpan(llvm::DIType *,uint64_t,uint64_t);
inline bool numericUnionStorageSpan(llvm::DIType *,uint64_t,uint64_t);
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
  SmallVector<Value *,16> pending;SmallPtrSet<Value *,32> seen;
  SmallPtrSet<Argument *,8> roots;bool copied=false;
  auto addRoot=[&](Argument *root) {
    if(roots.insert(root).second)pending.push_back(root);
  };
  // A saved choice can combine an in-object address, a loaded representation
  // and NULL. Close each incoming record's entire graph together; the joined
  // value must remain an observation and must never become an access address.
  auto savedOrigins=[&](Value *saved,Argument *destination) {
    SmallPtrSet<Value *,16> active,proved;unsigned remaining=256;
    auto visit=[&](auto &&self,Value *value)->bool {
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
      int64_t at=0;
      if(auto *root=rootOf(value,at)) {
        addRoot(root);copied|=destination && root!=destination;return true;
      }
      if(literalPointerStorage(*value))return true;
      if(proved.contains(value))return true;
      if(!remaining || !active.insert(value).second)return false;
      --remaining;
      struct Pop {SmallPtrSet<Value *,16> &active;Value *value;
        ~Pop(){active.erase(value);} } pop{active,value};
      bool valid=false;
      if(auto *load=dyn_cast<LoadInst>(value)) {
        auto *root=rootOf(load->getPointerOperand(),at);
        auto *record=root ? representationSourceRecord(root,false) : nullptr;
        valid=record && !load->isAtomic() && pointerSourceSpan(record,at,8,8) &&
            numericPointerRead(*load);
        if(valid){addRoot(root);copied|=destination && root!=destination;}
      } else if(auto *join=dyn_cast<PHINode>(value)) {
        valid=join->getNumIncomingValues()!=0 && numericPointerRead(*join);
        for(Value *incoming:join->incoming_values())valid&=self(self,incoming);
      } else if(auto *choice=dyn_cast<SelectInst>(value)) {
        valid=numericPointerRead(*choice) && self(self,choice->getTrueValue()) &&
            self(self,choice->getFalseValue());
      }
      if(valid)proved.insert(value);
      return valid;
    };
    return visit(visit,saved);
  };
  if(!savedOrigins(&origin,nullptr) || roots.empty())return false;
  auto scalarSpan=[&](DIType *record,uint64_t at,uint64_t bytes) {
    if(scalarSourceSpan(record,at,bytes) || scalarBitfieldStorageSpan(record,at,bytes) ||
        numericUnionStorageSpan(record,at,bytes))return true;
    // Coalesced accesses may cross adjacent numeric members, but not padding,
    // pointer slots or annotated storage. Keep the original width/order.
    if(!bytes || bytes>65536)return false;
    for(uint64_t byte=0;byte<bytes;++byte)
      if(at>UINT64_MAX-byte || !scalarSourceSpan(record,at+byte,1))return false;
    return true;
  };
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    int64_t at=0;auto *root=rootOf(value,at);if(!root)return false;
    auto *record=representationSourceRecord(root,false);
    for(Use &use:value->uses()) {
      auto *user=use.getUser();if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *compare=dyn_cast<ICmpInst>(user)) {
        // A NULL-sensitive sibling keeps its own optional writer ABI. Do not
        // infer non-nullness here, or allow interior/relational observations.
        if(value!=root || at || !compare->isEquality() ||
            (!isa<ConstantPointerNull>(compare->getOperand(0)) &&
             !isa<ConstantPointerNull>(compare->getOperand(1))))return false;
        continue;
      }
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {
        if(!savedOrigins(cast<Value>(user),root))return false;
        continue;
      }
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
      if(auto *memory=dyn_cast<MemIntrinsic>(user)) {
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        auto *transfer=dyn_cast<MemTransferInst>(memory);
        if((memory->getDest()!=value && (!transfer || transfer->getSource()!=value)) ||
            !length || length->getValue().getActiveBits()>64 ||
            !scalarSpan(record,at,length->getZExtValue()))return false;
        continue;
      }
      if(auto *call=dyn_cast<CallBase>(user)) {
        auto memory=protectedStoreMemoryAccess(*call,use);
        // The lifted operation's existing footprint must address this exact
        // source scalar storage. Do not infer an effect from an opcode name,
        // turn address copies into references, or accept unknown callees.
        if(!memory || !scalarSpan(record,at,memory->bytes))return false;
        continue;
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
      if(type->isIntegerTy() && scalarSpan(record,at,bytes))continue;
      if(!type->isPointerTy() || type->getPointerAddressSpace() || bytes!=8 ||
          !pointerSourceSpan(record,at,8,8))return false;
      if(load && !load->isAtomic() && numericPointerRead(*load))continue;
      if(!store || store->isAtomic())return false;
      // Preserve the existing independent numeric-load profile. Only a mixed
      // choice containing actual incoming addresses needs the joint proof.
      if(literalPointerStorage(*store->getValueOperand()) ||
          loadedPointerRepresentation(*store->getValueOperand()))continue;
      if(!savedOrigins(store->getValueOperand(),root))return false;
    }
  }
  return copied;
}
} // namespace ebpfos
