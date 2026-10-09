// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "pointer_representation_stores.h"
#include "numeric_address_uses.h"
#include "readonly_source_types.h"
#include "checked_read_body.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// An incoming address saved in unowned storage remains representation bits.
// Close every sibling use before changing its ABI: only scalar reads, numeric
// observations, NULL equality and full-slot copies qualify. A read is checked
// independently; copying never grants writable pointee or reference authority.
inline bool incomingAddressCopyArgument(llvm::Argument &argument) {
  using namespace llvm;
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr())return false;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(argument)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getSizeInBits()!=64 ||
      pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty() ||
      !readonlySourcePointee(pointer->getBaseType()))return false;
  SmallVector<Value *,16> pending{&argument};SmallPtrSet<Value *,32> seen;
  bool copied=false;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(Use &use:value->uses()) {
      User *user=use.getUser();
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *store=dyn_cast<StoreInst>(user)) {
        // Only the original incoming value is saved; derived views require
        // their own logical pointer contract. Output bounds stay independent.
        if(value!=&argument || &use!=&store->getOperandUse(0) ||
            !pointerRepresentationStore(*store))return false;
        copied=true;continue;
      }
      if(auto *load=dyn_cast<LoadInst>(user)) {
        auto *type=load->getType();
        if(load->getPointerOperand()!=value || load->isAtomic() ||
            (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
             !type->isIntegerTy(32) && !type->isIntegerTy(64)))return false;
        continue;
      }
      if(auto *compare=dyn_cast<ICmpInst>(user)) {
        if(!compare->isEquality() || (!isa<ConstantPointerNull>(compare->getOperand(0)) &&
            !isa<ConstantPointerNull>(compare->getOperand(1))))return false;
        continue;
      }
      if(auto *conversion=dyn_cast<PtrToIntInst>(user)) {
        if(!conversion->getType()->isIntegerTy(64) || !numericAddressUses(*conversion))return false;
        continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace())return false;
        pending.push_back(gep);continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return false;
        pending.push_back(cast);continue;
      }
      auto *call=dyn_cast<CallInst>(user);auto *callee=call ? call->getCalledFunction() : nullptr;
      if(!call || !call->isArgOperand(&use) || call->getArgOperandNo(&use)!=0 ||
          call->hasOperandBundles() || call->isMustTailCall() || !callee ||
          call->getFunctionType()!=callee->getFunctionType() || !checkedReadBody(*callee))return false;
    }
  }
  return copied;
}
} // namespace ebpfos
