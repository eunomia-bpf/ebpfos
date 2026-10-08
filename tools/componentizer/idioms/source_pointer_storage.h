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
inline bool pointerSourceSpan(llvm::DIType *type,uint64_t offset,uint64_t bytes,
                              uint64_t pointerBytes) {
  using namespace llvm;
  type=mutableStorageType(type);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  if(auto *pointer=dyn_cast<DIDerivedType>(type))
    return pointer->getTag()==dwarf::DW_TAG_pointer_type && pointer->getAnnotations().empty() &&
        !pointer->getDWARFAddressSpace() && !offset && bytes==pointerBytes && bits/8==pointerBytes;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && pointerSourceSpan(element,offset%(width/8),bytes,pointerBytes);
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() || member->getOffsetInBits()%8)continue;
    uint64_t start=member->getOffsetInBits()/8,size=member->getSizeInBits();
    if(size && !(size%8) && offset>=start && offset-start<size/8 && bytes<=size/8-(offset-start) &&
        pointerSourceSpan(member->getBaseType(),offset-start,bytes,pointerBytes))return true;
  }
  return false;
}
} // namespace ebpfos
