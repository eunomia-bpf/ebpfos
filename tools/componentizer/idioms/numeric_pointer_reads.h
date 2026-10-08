// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_address_uses.h"
#include "pointer_representation_stores.h"

namespace ebpfos {
// Reading an address representation does not acquire a reference or a pointer
// capability. Follow comparisons, offsets and explicit integer observations.
// Complete mutable output slots can observe loaded
// address representations; no dereference, pointer return or unknown escape.
inline bool numericPointerRead(llvm::Value &root) {
  using namespace llvm;
  if (!root.getType()->isPointerTy() || root.getType()->getPointerAddressSpace()) return false;
  SmallVector<Value *, 8> pending{&root};
  SmallPtrSet<Value *, 16> seen;
  while (!pending.empty()) {
    auto *value = pending.pop_back_val();
    if (!seen.insert(value).second) continue;
    for (User *user : value->users()) {
      if (isa<DbgVariableIntrinsic>(user)) continue;
      if (auto *integer = dyn_cast<PtrToIntInst>(user)) {
        if (integer->getPointerOperand() != value || !numericAddressUses(*integer)) return false;
        continue;
      }
      if (auto *compare = dyn_cast<ICmpInst>(user)) {
        continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getValueOperand()!=value || !pointerRepresentationStore(*store))return false;
        continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace())return false;
        pending.push_back(gep);continue;
      }
      if (auto *cast = dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace()) return false;
        pending.push_back(cast);
        continue;
      }
      return false;
    }
  }
  return true;
}
// A stored view must originate solely in non-atomic address-representation
// loads. The existing read lowering returns those bits as scalar integers.
// Derived addresses retain their original arithmetic and comparisons, without
// acquiring a pointer capability. Actual incoming pointers remain excluded.
inline bool loadedPointerRepresentation(llvm::Value &root) {
  using namespace llvm;
  SmallVector<Value *,8> pending{&root};SmallPtrSet<Value *,16> seen;
  bool loaded=false;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
    if(auto *load=dyn_cast<LoadInst>(value)) {
      if(load->isAtomic() || !numericPointerRead(*load))return false;
      loaded=true;continue;
    }
    if(isa<ConstantPointerNull>(value))continue;
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      pending.push_back(gep->getPointerOperand());continue;
    }
    if(auto *cast=dyn_cast<BitCastInst>(value)) {
      pending.push_back(cast->getOperand(0));continue;
    }
    return false; // Incoming capabilities, arbitrary integers and escapes.
  }
  return loaded;
}
// A source pointer argument used solely for comparisons and full-slot address
// observations supplies representation bits, not a consumed reference. Every
// use, including siblings of this derived view, must be closed; source argument
// annotations remain excluded. The caller keeps its lifetime obligations and
// the destination acquires neither ownership nor a dereference capability.
inline bool argumentPointerRepresentation(llvm::Value &root) {
  using namespace llvm;
  Value *value=&root;
  SmallPtrSet<Value *,16> seen;
  while(seen.insert(value).second) {
    if(auto *argument=dyn_cast<Argument>(value)) {
      if(argument->hasByValAttr() || argument->hasInAllocaAttr() ||
          argument->hasPreallocatedAttr())return false;
      auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument)));
      return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getAnnotations().empty() && !pointer->getDWARFAddressSpace() &&
          pointer->getSizeInBits()==64 && numericPointerRead(*argument);
    }
    if(auto *gep=dyn_cast<GetElementPtrInst>(value))value=gep->getPointerOperand();
    else if(auto *cast=dyn_cast<BitCastInst>(value))value=cast->getOperand(0);
    else return false;
  }
  return false;
}
} // namespace ebpfos
