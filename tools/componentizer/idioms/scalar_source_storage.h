// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_pointer_storage.h"
#include "../btf_image_types.h"
#include <algorithm>
#include <map>

namespace ebpfos {
// Valid ABI-alignment tags describe layout, not memory authority. Keep all
// other annotations and const qualifications in the source storage proof.
// Source layouts provide byte extents, not native BTF identity. Retain const
// and annotated views as separate contracts; neither can grant mutable bytes.
inline bool scalarSourceStorage(llvm::DIType *type) {
  using namespace llvm;
  type=mutableStorageType(type);
  if(auto *basic=dyn_cast_or_null<DIBasicType>(type)) {
    unsigned encoding=basic->getEncoding();
    return encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
        encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char ||
        encoding==dwarf::DW_ATE_boolean;
  }
  auto *record=dyn_cast_or_null<DICompositeType>(type);
  if(!record || record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record))return false;
  if(record->getTag()==dwarf::DW_TAG_enumeration_type)return record->getSizeInBits()!=0;
  if(record->getTag()==dwarf::DW_TAG_array_type)return scalarSourceStorage(record->getBaseType());
  if(record->getTag()!=dwarf::DW_TAG_structure_type && record->getTag()!=dwarf::DW_TAG_union_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() ||
        !scalarSourceStorage(member->getBaseType()))return false;
  }
  return true;
}
inline bool scalarSourceSpan(llvm::DIType *type,uint64_t offset,uint64_t bytes) {
  using namespace llvm;
  type=mutableStorageType(type);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  // A complete mutable scalar-only aggregate has no pointer representations
  // or qualified members. Its padding is ordinary numeric storage too. Keep
  // the original byte operations and extent; initialized caller bytes and
  // bounds remain stock obligations. Mixed pointer, const and tagged records
  // still require the exact member proofs below.
  if(scalarSourceStorage(type))return true;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record))return false;
  if(record->getTag()==dwarf::DW_TAG_enumeration_type)return true;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && scalarSourceSpan(element,offset%(width/8),bytes);
  }
  bool unionView=record->getTag()==dwarf::DW_TAG_union_type;
  if(!unionView && record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  if(unionView) {
    // Every intersected alternative must contain only mutable numeric bytes.
    // A shorter alternative contributes its actual fields and then union
    // padding, not a field extending to the largest alternative's extent.
    // Pointer/owned/const fields still exclude every byte they overlap. This
    // introduces no active-member assumption or pointer authority.
    bool alternative=false;
    for(DINode *node:record->getElements()) {
      auto *member=dyn_cast<DIDerivedType>(node);
      if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
      if(member->isStaticMember())continue;
      uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
      auto *base=mutableStorageType(member->getBaseType());
      if(member->isBitField() || start%8 || !size || size%8 ||
          start>bits || size>bits-start)return false;
      uint64_t begin=offset*8,end=(offset+bytes)*8;
      if(start<end && begin<start+size) {
        uint64_t first=std::max(begin,start),last=std::min(end,start+size);
        if(!member->getAnnotations().empty() || !base || base->getSizeInBits()!=size ||
            !scalarSourceSpan(base,(first-start)/8,(last-first)/8))return false;
      }
      alternative=true;
    }
    return alternative;
  }
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() || member->getOffsetInBits()%8)continue;
    uint64_t start=member->getOffsetInBits()/8;
    uint64_t size=member->getSizeInBits();
    if(size && !(size%8) && offset>=start && offset-start<size/8 &&
        bytes<=size/8-(offset-start) && scalarSourceSpan(member->getBaseType(),offset-start,bytes))return true;
  }
  // A gap in a complete source struct is numeric padding. Check every
  // intersected member independently: padding cannot grant access to a
  // pointer representation, qualified storage or an unknown/overlapping view.
  uint64_t begin=offset*8,end=begin+bytes*8;
  std::map<uint64_t,uint64_t> bitfieldEnds;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || !member->isBitField())continue;
    auto *storage=dyn_cast_or_null<ConstantInt>(member->getStorageOffsetInBits());
    uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
    if(!storage || storage->getValue().getActiveBits()>64 || start>bits || size>bits-start)continue;
    uint64_t unit=storage->getZExtValue();if(unit>start)continue;
    bitfieldEnds[unit]=std::max(bitfieldEnds[unit],start+size);
  }
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
    if(member->isStaticMember())continue;
    uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
    if(emptySourceRecordMember(*member,bits))continue;
    auto *base=mutableStorageType(member->getBaseType());
    if(member->isBitField()) {
      // A byte span can cross numeric bitfield units and adjacent padding.
      // Protect the entire declared storage unit, including shared bits:
      // qualified or annotated fields cannot become writable through padding.
      auto *storage=dyn_cast_or_null<ConstantInt>(member->getStorageOffsetInBits());
      uint64_t width=base ? base->getSizeInBits() : 0;
      if(!storage || storage->getValue().getActiveBits()>64 || !size ||
          (width!=8 && width!=16 && width!=32 && width!=64))return false;
      uint64_t unit=storage->getZExtValue();
      if(unit>bits || unit%8 || size>width || start<unit || start>=bits || size>bits-start)return false;
      // Clang may give consecutive bitfields one coalesced storage base,
      // wider than each field's C integer type. Include the whole group;
      // every intersected member still has its independent scalar/qualifier
      // check below, and the complete object's bounds remain authoritative.
      width=std::min(std::max(width,bitfieldEnds.at(unit)-unit),bits-unit);
      if(unit>=end || begin>=unit+width)continue;
      if(!member->getAnnotations().empty() || !scalarSourceStorage(base))return false;
      continue;
    }
    // An unrelated qualified member still fixes its declared extent. Resolve
    // that layout without granting mutable access; intersecting bytes must
    // satisfy the original qualifier and annotation checks below.
    auto *extent=member->getBaseType();
    SmallPtrSet<DIType *,8> extentSeen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(extent)) {
      if(!extentSeen.insert(extent).second)return false;
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      extent=derived->getBaseType();
    }
    if(!extent || !size || extent->getSizeInBits()!=size ||
        start>bits || size>bits-start)return false;
    if(start>=end || begin>=start+size)continue;
    if(!base)return false;
    if(!member->getAnnotations().empty() || start%8 || size%8)return false;
    uint64_t first=std::max(begin,start),last=std::min(end,start+size);
    if(!scalarSourceSpan(member->getBaseType(),(first-start)/8,(last-first)/8))return false;
  }
  return true;
}
} // namespace ebpfos
