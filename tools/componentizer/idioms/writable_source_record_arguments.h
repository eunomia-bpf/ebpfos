// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_record_arguments.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"

namespace ebpfos {
// Source layouts provide byte extents, not native BTF identity. Retain const
// and annotated views as separate contracts; neither can grant mutable bytes.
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
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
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
  if(isa<DIBasicType>(type))return scalarSourceStorage(type);
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_enumeration_type)return true;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && scalarSourceSpan(element,offset%(width/8),bytes);
  }
  bool unionView=record->getTag()==dwarf::DW_TAG_union_type;
  if(!unionView && record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  if(unionView && !scalarSourceStorage(record))return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() || member->getOffsetInBits()%8)continue;
    uint64_t start=member->getOffsetInBits()/8;
    uint64_t size=member->getSizeInBits();
    if(size && !(size%8) && offset>=start && offset-start<size/8 &&
        bytes<=size/8-(offset-start) && scalarSourceSpan(member->getBaseType(),offset-start,bytes))return true;
  }
  return false; // Padding, crossed fields and pointer representations grant none.
}
inline bool writableSourceRecordArgument(llvm::Argument &argument,llvm::DIType *source) {
  using namespace llvm;
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return false;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || !pointer->getAnnotations().empty() ||
      pointer->getSizeInBits()!=argument.getParent()->getParent()->getDataLayout().getPointerSizeInBits(0))return false;
  auto *record=dyn_cast_or_null<DICompositeType>(mutableStorageType(pointer->getBaseType()));
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
      !record->getAnnotations().empty() || !record->getSizeInBits() || record->getSizeInBits()%8)return false;
  return boundedRecordWriterView(argument,
      [&](uint64_t offset,uint64_t bytes) {return scalarSourceSpan(record,offset,bytes);},
      [](uint64_t,uint64_t) {return false;});
}
} // namespace ebpfos
