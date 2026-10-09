// SPDX-License-Identifier: GPL-2.0-only
#pragma once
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
// A full mutable pointer slot can hold NULL or supply opaque numeric bits.
// Source layout establishes only that slot's storage, never its pointee,
// native identity, lifetime or reference ownership. Mixed unions grant none.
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
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=pointerSlotStorageType(record->getBaseType(),nullRcuSlot);
    uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && pointerSourceSpan(element,offset%(width/8),bytes,pointerBytes,nullRcuSlot);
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
