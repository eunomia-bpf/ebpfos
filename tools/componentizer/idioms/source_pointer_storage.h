// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"

namespace ebpfos {
inline llvm::DIType *mutableStorageType(llvm::DIType *type) {
  using namespace llvm;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!derived->getAnnotations().empty())return nullptr;
    unsigned tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
        tag!=dwarf::DW_TAG_restrict_type)break;
    type=derived->getBaseType();
  }
  return type;
}
// A complete empty C struct occupies no bytes. Its member is layout only:
// flexible arrays, incomplete layouts, const and ownership tags are not empty
// storage, even when the retained member size is zero.
inline bool emptySourceRecordMember(llvm::DIDerivedType &member,uint64_t containerBits) {
  using namespace llvm;
  auto *record=dyn_cast_or_null<DICompositeType>(mutableStorageType(member.getBaseType()));
  return member.getTag()==dwarf::DW_TAG_member && !member.isStaticMember() &&
      !member.getSizeInBits() && member.getOffsetInBits()<=containerBits &&
      !(member.getOffsetInBits()%8) && !member.isBitField() &&
      member.getAnnotations().empty() && record &&
      record->getTag()==dwarf::DW_TAG_structure_type && !record->isForwardDecl() &&
      !ImageTypes::hasOtherTypeAnnotations(record) && !record->getSizeInBits() &&
      record->getElements().empty();
}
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
  if(!record || record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record))return false;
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
// A full mutable pointer slot can hold NULL or supply opaque numeric bits.
// Source layout establishes only that slot's storage, never its pointee,
// native identity, lifetime or reference ownership. Union alternatives must
// all describe unowned storage; a pointer view grants no active-member fact.
inline bool sourceRcuSlotAnnotations(llvm::DIDerivedType &pointer) {
  using namespace llvm;
  if(pointer.getAnnotations().empty())return false;
  for(const MDOperand &operand:pointer.getAnnotations()->operands()) {
    auto *annotation=dyn_cast_or_null<MDNode>(operand.get());
    if(!annotation || annotation->getNumOperands()!=2)return false;
    auto *kind=dyn_cast_or_null<MDString>(annotation->getOperand(0));
    auto *name=dyn_cast_or_null<MDString>(annotation->getOperand(1));
    if(!kind || !name || kind->getString()!="btf_type_tag" || name->getString()!="rcu")return false;
  }
  return true;
}
inline llvm::DIType *pointerSlotStorageType(llvm::DIType *type,bool nullRcuSlot) {
  using namespace llvm;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!derived->getAnnotations().empty()) {
      return nullRcuSlot && derived->getTag()==dwarf::DW_TAG_pointer_type &&
          sourceRcuSlotAnnotations(*derived) ? type : nullptr;
    }
    unsigned tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
        tag!=dwarf::DW_TAG_restrict_type)break;
    type=derived->getBaseType();
  }
  return type;
}
inline bool pointerSourceSpan(llvm::DIType *type,uint64_t offset,uint64_t bytes,
                              uint64_t pointerBytes,bool nullRcuSlot=false) {
  using namespace llvm;
  // An RCU type tag describes the dereference domain, not an owned reference.
  // Only the dedicated NULL-store proof can use this storage view. It neither
  // admits reads/live stores nor consumes any caller reference obligation.
  type=pointerSlotStorageType(type,nullRcuSlot);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  if(auto *pointer=dyn_cast<DIDerivedType>(type))
    return pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        (pointer->getAnnotations().empty() || (nullRcuSlot && sourceRcuSlotAnnotations(*pointer))) &&
        !pointer->getDWARFAddressSpace() && !offset && bytes==pointerBytes && bits/8==pointerBytes;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record))return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=pointerSlotStorageType(record->getBaseType(),nullRcuSlot);
    uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && pointerSourceSpan(element,offset%(width/8),bytes,pointerBytes,nullRcuSlot);
  }
  if(record->getTag()==dwarf::DW_TAG_union_type) {
    // A complete declared pointer representation can be copied through a
    // union. Every alternative must be unowned, even when it does not cover
    // this slot. No copied bits become a pointer capability or a reference.
    SmallPtrSet<DIType *,16> active;
    if(bytes!=pointerBytes || !unownedRecordRepresentation(record,active))return false;
    bool pointerView=false;
    for(DINode *node:record->getElements()) {
      auto *member=dyn_cast<DIDerivedType>(node);
      if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
      if(member->isStaticMember())continue;
      auto *base=mutableStorageType(member->getBaseType());
      uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
      if(member->isBitField() || !member->getAnnotations().empty() || !base ||
          !size || size!=base->getSizeInBits() || start%8 || size%8 ||
          start>bits || size>bits-start)return false;
      start/=8;size/=8;
      if(offset>=start && offset-start<size && bytes<=size-(offset-start) &&
          pointerSourceSpan(base,offset-start,bytes,pointerBytes))pointerView=true;
    }
    return pointerView;
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() || member->getOffsetInBits()%8)continue;
    uint64_t start=member->getOffsetInBits()/8,size=member->getSizeInBits();
    if(size && !(size%8) && offset>=start && offset-start<size/8 && bytes<=size/8-(offset-start) &&
        pointerSourceSpan(member->getBaseType(),offset-start,bytes,pointerBytes,nullRcuSlot))return true;
  }
  return false;
}
} // namespace ebpfos
