// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "pointer_representation_stores.h"
#include "numeric_address_uses.h"
#include "readonly_source_types.h"
#include "checked_read_body.h"
#include "numeric_pointer_reads.h"
#include "checked_pointer_reads.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// A const source view may be read and its address observed. Strip only these
// outer read qualifiers for layout lookup; never change the retained source
// type or the qualifiers/ownership of any member or destination slot.
inline llvm::DIType *incomingReadObject(llvm::Argument &argument) {
  using namespace llvm;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(argument)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !readonlySourcePointee(pointer->getBaseType()))return nullptr;
  DIType *type=pointer->getBaseType();SmallPtrSet<DIType *,8> seen;
  while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!seen.insert(type).second || !qualifier->getAnnotations().empty())return nullptr;
    unsigned tag=qualifier->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    type=qualifier->getBaseType();
  }
  return type;
}
// Fixed views stay within the actual incoming source object. This proves only
// an address observation; it does not grant access through the saved value.
inline llvm::Argument *incomingAddressCopyRoot(llvm::Value &value) {
  using namespace llvm;
  auto *instruction=dyn_cast<Instruction>(&value);
  auto *argument=dyn_cast<Argument>(&value);
  auto *module=argument ? argument->getParent()->getParent() :
      instruction ? instruction->getModule() : nullptr;
  if(!module || !value.getType()->isPointerTy() || value.getType()->getPointerAddressSpace())return nullptr;
  int64_t offset=0;
  auto *root=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(&value,offset,module->getDataLayout()));
  if(!root || offset<0)return nullptr;
  if(&value==root)return root;
  auto *source=incomingReadObject(*root);
  uint64_t bits=source ? source->getSizeInBits() : 0;
  return bits && !(bits%8) && uint64_t(offset)<bits/8 ? root : nullptr;
}
// An incoming address saved in unowned storage remains representation bits.
// Close every sibling use before changing its ABI: scalar or full unowned
// address-slot reads, numeric observations, NULL equality and full-slot copies.
// Reads are checked independently; copies grant no pointee or reference authority.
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
        // Original addresses and fixed in-object views retain their source
        // arithmetic and logical type. Output bounds stay independent.
        if(incomingAddressCopyRoot(*value)!=&argument || &use!=&store->getOperandUse(0) ||
            !pointerRepresentationStore(*store))return false;
        copied=true;continue;
      }
      if(auto *load=dyn_cast<LoadInst>(user)) {
        auto *type=load->getType();
        int64_t offset=0;
        auto *base=GetPointerBaseWithConstantOffset(value,offset,argument.getParent()->getParent()->getDataLayout());
        bool representation=type->isPointerTy() && !type->getPointerAddressSpace() &&
            base==&argument && offset>=0 &&
            pointerSourceSpan(incomingReadObject(argument),offset,8,8) && numericPointerRead(*load);
        if(load->getPointerOperand()!=value || load->isAtomic() ||
            (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
             !type->isIntegerTy(32) && !type->isIntegerTy(64) && !representation))return false;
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
      if(!call || !call->isArgOperand(&use) ||
          call->hasOperandBundles() || call->isMustTailCall() || !callee ||
          call->getFunctionType()!=callee->getFunctionType())return false;
      // The saved address remains bits when another compiled function reads
      // this view. Recheck its whole graph while its body is available; only
      // preparation's read contract can stand in for an extracted declaration.
      // Other arguments and effects keep their own ordinary call checks.
      if(!closedReadArgumentCall(*call,use) &&
          (call->getArgOperandNo(&use)!=0 || !checkedReadBody(*callee)))return false;
    }
  }
  return copied;
}
inline bool incomingAddressCopyValue(llvm::Value &value) {
  auto *root=incomingAddressCopyRoot(value);
  return root && incomingAddressCopyArgument(*root);
}
} // namespace ebpfos
