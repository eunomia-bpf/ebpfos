// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_pointer_storage.h"
#include "writable_scalar_arguments.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos {
// A complete object copy preserves representation bits, including union views.
// It neither moves a reference nor makes a copied pointer dereferenceable.
// Exclude declared ownership, const members and foreign address spaces; pointer
// pointees are not part of the copied storage and may remain incomplete.
inline bool unownedRecordRepresentation(llvm::DIType *source,
                                       llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  auto *type=mutableStorageType(source);
  if(!type || !type->getSizeInBits() || !active.insert(type).second)return false;
  struct Pop {SmallPtrSetImpl<DIType *> &active;DIType *type;
    ~Pop(){active.erase(type);} } pop{active,type};
  if(auto *basic=dyn_cast<DIBasicType>(type)) {
    auto encoding=basic->getEncoding();
    return encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
        encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char ||
        encoding==dwarf::DW_ATE_boolean;
  }
  if(auto *pointer=dyn_cast<DIDerivedType>(type))
    return pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        pointer->getAnnotations().empty() && !pointer->getDWARFAddressSpace() &&
        pointer->getSizeInBits()==64;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_enumeration_type)return true;
  if(record->getTag()==dwarf::DW_TAG_array_type)
    return unownedRecordRepresentation(record->getBaseType(),active);
  if(record->getTag()!=dwarf::DW_TAG_structure_type &&
      record->getTag()!=dwarf::DW_TAG_union_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
    if(member->isStaticMember())continue;
    if(!member->getAnnotations().empty() ||
        !unownedRecordRepresentation(member->getBaseType(),active))return false;
  }
  return true;
}
inline llvm::DIType *representationRecord(llvm::Value *address,bool reading) {
  using namespace llvm;
  auto *argument=dyn_cast<Argument>(address);
  if(!argument || !argument->getType()->isPointerTy() ||
      argument->hasByValAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr() || argument->getType()->getPointerAddressSpace())return nullptr;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits()!=64 || !pointer->getAnnotations().empty() ||
      pointer->getDWARFAddressSpace())return nullptr;
  auto *record=mutableStorageType(pointer->getBaseType());
  if(reading)while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(record)) {
    if(qualifier->getTag()!=dwarf::DW_TAG_const_type ||
        !qualifier->getAnnotations().empty())break;
    record=mutableStorageType(qualifier->getBaseType());
  }
  auto *aggregate=dyn_cast_or_null<DICompositeType>(record);
  if(!aggregate || aggregate->getTag()!=dwarf::DW_TAG_structure_type)return nullptr;
  SmallPtrSet<DIType *,16> active;
  return unownedRecordRepresentation(record,active) ? record : nullptr;
}
inline bool completeRecordRepresentationTransfer(llvm::MemTransferInst &copy) {
  using namespace llvm;
  auto *length=dyn_cast<ConstantInt>(copy.getLength());
  if(!length || length->getValue().getActiveBits()>64 ||
      copy.getDestAddressSpace() || copy.getSourceAddressSpace() ||
      copy.getModule()->getDataLayout().getPointerSize(0)!=8 ||
      copy.getModule()->getDataLayout().isNonIntegralPointerType(copy.getDest()->getType()) ||
      copy.getModule()->getDataLayout().isNonIntegralPointerType(copy.getSource()->getType()))return false;
  int64_t to=0,from=0;const auto &layout=copy.getModule()->getDataLayout();
  auto *destination=GetPointerBaseWithConstantOffset(copy.getDest(),to,layout);
  auto *source=GetPointerBaseWithConstantOffset(copy.getSource(),from,layout);
  auto *type=representationRecord(destination,false);
  return type && !to && !from && type==representationRecord(source,true) &&
      !(type->getSizeInBits()%8) && length->getZExtValue()==type->getSizeInBits()/8;
}
inline bool completeRecordRepresentationClear(llvm::MemSetInst &fill) {
  using namespace llvm;
  auto *byte=dyn_cast<ConstantInt>(fill.getValue());
  auto *length=dyn_cast<ConstantInt>(fill.getLength());
  if(!byte || !byte->isZero() || !length ||
      length->getValue().getActiveBits()>64 || fill.getDestAddressSpace() ||
      fill.getModule()->getDataLayout().getPointerSize(0)!=8 ||
      fill.getModule()->getDataLayout().isNonIntegralPointerType(fill.getDest()->getType()))return false;
  int64_t offset=0;
  auto *address=GetPointerBaseWithConstantOffset(fill.getDest(),offset,
      fill.getModule()->getDataLayout());
  auto *type=representationRecord(address,false);
  return type && !offset && !(type->getSizeInBits()%8) &&
      length->getZExtValue()==type->getSizeInBits()/8;
}
// A copy-only source needs its byte extent, not native record identity or
// typed-pointer field loads. Leave NULL guards intact; stock verification must
// prove each actual read safe. Other uses and source tags retain their ABI.
inline bool recordRepresentationReader(llvm::Argument &argument) {
  using namespace llvm;
  auto *record=representationRecord(&argument,true);
  if(!record)return false;
  // Retain the already established byte interface across extraction and BTF
  // recovery; destination annotations need not be rediscovered as source facts.
  auto retained=argument.getParent()->getAttributes().getParamAttr(
      argument.getArgNo(),"ebpfos.record.representation.reader.extent");
  if(retained.isStringAttribute() &&
      retained.getValueAsString()==std::to_string(record->getSizeInBits()/8))return true;
  bool copied=false;
  for(User *user:argument.users()) {
    if(isa<DbgVariableIntrinsic>(user))continue;
    if(auto *compare=dyn_cast<ICmpInst>(user)) {
      if(!compare->isEquality() || !isa<ConstantPointerNull>(
          compare->getOperand(compare->getOperand(0)==&argument ? 1 : 0)))return false;
      continue;
    }
    auto *copy=dyn_cast<MemTransferInst>(user);
    if(!copy || copy->getSource()!=&argument || copy->getDest()==&argument ||
        !completeRecordRepresentationTransfer(*copy))return false;
    copied=true;
  }
  return copied;
}
} // namespace ebpfos
