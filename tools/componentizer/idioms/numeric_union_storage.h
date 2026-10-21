// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "record_representation_transfers.h"

namespace ebpfos {
inline bool scalarSourceSpan(llvm::DIType *,uint64_t,uint64_t);
// A mutable union may expose the same integer through a const read alias.
// That alias contributes no write authority. Only a separate mutable scalar
// alternative can authorize the access below; annotations, pointer aliases,
// nested const records and a const union object keep their original exclusions.
inline llvm::DIType *constNumericUnionAlias(llvm::DIType *source) {
  using namespace llvm;
  bool constant=false;SmallPtrSet<DIType *,8> seen;
  auto *type=source;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!seen.insert(type).second || !derived->getAnnotations().empty())return nullptr;
    unsigned tag=derived->getTag();
    if(tag==dwarf::DW_TAG_const_type)constant=true;
    else if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
        tag!=dwarf::DW_TAG_restrict_type)return nullptr;
    type=derived->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(type);
  return constant && type && type->getSizeInBits() &&
      (isa<DIBasicType>(type) || (record && record->getTag()==dwarf::DW_TAG_enumeration_type)) &&
      scalarSourceSpan(type,0,type->getSizeInBits()/8) ? type : nullptr;
}
// A declared numeric union view may overlap unowned representations.
// These are storage bits, not references: no active-member fact, pointee type,
// dereference authority or reference consumption follows. The writer retains
// its pointer-use checks; scalar bits cannot satisfy stock pointer checks.
// Calls require the original complete object. A narrower numeric view preserves
// untouched bytes; qualified/ownership-tagged overlaps cannot use this view.
inline bool numericUnionStorageSpan(llvm::DIType *source,uint64_t offset,uint64_t bytes) {
  using namespace llvm;
  auto *type=mutableStorageType(source);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());
    uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && bytes<=width/8-offset%(width/8) &&
        numericUnionStorageSpan(element,offset%(width/8),bytes);
  }
  bool unionView=record->getTag()==dwarf::DW_TAG_union_type;
  if(!unionView && record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  bool numeric=false;
  uint64_t begin=offset*8,end=(offset+bytes)*8;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
    if(member->isStaticMember())continue;
    uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
    if(emptySourceRecordMember(*member,bits))continue;
    if(!size || start>bits || size>bits-start)return false;
    if(start>=end || begin>=start+size)continue;
    auto *base=mutableStorageType(member->getBaseType());
    auto *readAlias=unionView ? constNumericUnionAlias(member->getBaseType()) : nullptr;
    if(readAlias)base=readAlias;
    if(member->isBitField() || !member->getAnnotations().empty() || !base ||
        start%8 || size%8 || base->getSizeInBits()!=size)return false;
    if(!unionView) {
      if(begin>=start && end<=start+size &&
          numericUnionStorageSpan(base,(begin-start)/8,bytes))return true;
      continue;
    }
    // One real scalar interpretation must cover the entire access. Other
    // alternatives may contribute padding but cannot invent a numeric view.
    if(!readAlias && begin>=start && end<=start+size &&
        scalarSourceSpan(base,(begin-start)/8,bytes))numeric=true;
    uint64_t first=std::max(begin,start),last=std::min(end,start+size);
    // A real numeric member may update only part of an overlapping unowned
    // representation. Require the whole alternative to be unowned in that
    // case; never turn the updated bits into a pointer or consume a reference.
    // No store is split, widened or replaced and untouched bytes stay intact.
    SmallPtrSet<DIType *,16> active;
    if(!scalarSourceSpan(base,(first-start)/8,(last-first)/8) &&
        !zeroRepresentationSpan(base,(first-start)/8,(last-first)/8) &&
        !unownedRecordRepresentation(base,active))return false;
  }
  return unionView && numeric;
}
} // namespace ebpfos
