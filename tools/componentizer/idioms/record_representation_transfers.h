// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_pointer_storage.h"
#include "writable_scalar_arguments.h"
#include "strided_writer_offsets.h"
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
inline llvm::DIType *representationSourceRecord(llvm::Value *address,bool reading) {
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
  if(!aggregate || aggregate->getTag()!=dwarf::DW_TAG_structure_type ||
      aggregate->isForwardDecl() || !aggregate->getAnnotations().empty() ||
      !aggregate->getSizeInBits() || aggregate->getSizeInBits()%8)return nullptr;
  return record;
}
inline llvm::DIType *representationRecord(llvm::Value *address,bool reading) {
  auto *record=representationSourceRecord(address,reading);
  if(!record)return nullptr;
  using namespace llvm;
  SmallPtrSet<DIType *,16> active;
  return unownedRecordRepresentation(record,active) ? record : nullptr;
}

// A zero span may cover complete unowned pointer/union subobjects and numeric
// bytes between them. Partial pointer or union storage, qualifiers and ownership
// annotations remain excluded. Clearing representations consumes no reference.
inline bool zeroRepresentationSpan(llvm::DIType *source,uint64_t offset,uint64_t bytes) {
  using namespace llvm;
  auto *type=mutableStorageType(source);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  if(!offset && bytes==bits/8) {
    SmallPtrSet<DIType *,16> active;
    if(unownedRecordRepresentation(type,active))return true;
  }
  if(auto *basic=dyn_cast<DIBasicType>(type)) {
    unsigned encoding=basic->getEncoding();
    return encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
        encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char ||
        encoding==dwarf::DW_ATE_boolean;
  }
  if(auto *pointer=dyn_cast<DIDerivedType>(type))
    return pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        pointer->getAnnotations().empty() && !pointer->getDWARFAddressSpace() &&
        bits==64 && !offset && bytes==8;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_enumeration_type)return true;
  if(record->getTag()==dwarf::DW_TAG_union_type) {
    SmallPtrSet<DIType *,16> active;
    return !offset && bytes==bits/8 && unownedRecordRepresentation(record,active);
  }
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());
    uint64_t width=element ? element->getSizeInBits() : 0;
    if(!width || width%8)return false;
    width/=8;
    uint64_t first=std::min(bytes,width-offset%width);
    if(!zeroRepresentationSpan(element,offset%width,first))return false;
    bytes-=first;
    if(bytes>=width) {
      SmallPtrSet<DIType *,16> active;
      if(!unownedRecordRepresentation(element,active))return false;
      bytes%=width;
    }
    return !bytes || zeroRepresentationSpan(element,0,bytes);
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  uint64_t begin=offset*8,end=(offset+bytes)*8;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
    if(member->isStaticMember())continue;
    uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
    auto *base=mutableStorageType(member->getBaseType());
    if(!size || start>bits || size>bits-start)return false;
    if(start>=end || begin>=start+size)continue;
    if(member->isBitField() || !member->getAnnotations().empty() || !base ||
        base->getSizeInBits()!=size || start%8 || size%8)return false;
    uint64_t first=std::max(begin,start),last=std::min(end,start+size);
    if(!zeroRepresentationSpan(base,(first-start)/8,(last-first)/8))return false;
  }
  return true; // Remaining bytes are padding in this complete declared record.
}
// Resolve one complete declared subobject. Traversal through structs/arrays
// retains member qualifiers and ownership; a union may be copied as a whole
// but selecting one overlapping interpretation cannot establish this view.
inline llvm::DIType *completeRepresentationSubobject(llvm::DIType *source,
                                                    uint64_t offset,uint64_t bytes) {
  using namespace llvm;
  auto *type=mutableStorageType(source);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return nullptr;
  if(!offset && bytes==bits/8) {
    SmallPtrSet<DIType *,16> active;
    if(unownedRecordRepresentation(type,active))return type;
  }
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return nullptr;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());
    uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) ?
        completeRepresentationSubobject(element,offset%(width/8),bytes) : nullptr;
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return nullptr;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty())continue;
    uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
    auto *base=mutableStorageType(member->getBaseType());
    if(!base || !size || start%8 || size%8 || base->getSizeInBits()!=size ||
        start>bits || size>bits-start)continue;
    start/=8;size/=8;
    if(offset>=start && offset-start<size && bytes<=size-(offset-start))
      return completeRepresentationSubobject(base,offset-start,bytes);
  }
  return nullptr;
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
  auto *toRecord=representationSourceRecord(destination,false);
  auto *fromRecord=representationSourceRecord(source,true);
  if(to<0 || from<0 || !toRecord || !fromRecord)return false;
  auto *type=completeRepresentationSubobject(toRecord,to,length->getZExtValue());
  return type && type==completeRepresentationSubobject(fromRecord,from,length->getZExtValue());
}
inline bool boundedRecordRepresentationClear(llvm::MemSetInst &fill) {
  using namespace llvm;
  auto *byte=dyn_cast<ConstantInt>(fill.getValue());
  auto *length=dyn_cast<ConstantInt>(fill.getLength());
  if(!byte || !byte->isZero() || !length ||
      length->getValue().getActiveBits()>64 || fill.getDestAddressSpace() ||
      fill.getModule()->getDataLayout().getPointerSize(0)!=8 ||
      fill.getModule()->getDataLayout().isNonIntegralPointerType(fill.getDest()->getType()))return false;
  auto address=joinedWriterOffsets(fill.getDest());
  auto congruence=writerCongruence(fill.getDest());
  auto *type=address ? representationSourceRecord(address->root,false) : nullptr;
  return type && congruence && congruence->root==address->root &&
      stridedWriterOffsets(address->offsets,*congruence,0,[&](uint64_t offset) {
        return zeroRepresentationSpan(type,offset,length->getZExtValue());
      });
}
// A copy-only source needs its byte extent, not native record identity or
// typed-pointer field loads. Leave NULL guards intact; stock verification must
// prove each actual read safe. Other uses and source tags retain their ABI.
inline bool recordRepresentationReader(llvm::Argument &argument,bool *required=nullptr) {
  using namespace llvm;
  if(required)*required=false;
  auto *record=representationRecord(&argument,true);
  if(!record)return false;
  // Retain the already established byte interface across extraction and BTF
  // recovery; destination annotations need not be rediscovered as source facts.
  auto retained=argument.getParent()->getAttributes().getParamAttr(
      argument.getArgNo(),"ebpfos.record.representation.reader.extent");
  if(retained.isStringAttribute() &&
      retained.getValueAsString()==std::to_string(record->getSizeInBits()/8)) {
    if(required)*required=argument.getParent()->getAttributes().hasParamAttr(
        argument.getArgNo(),"ebpfos.record.representation.reader.required");
    return true;
  }
  bool copied=false,nullable=false;SmallVector<Value *,8> pending{&argument};
  SmallPtrSet<Value *,16> seen;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *compare=dyn_cast<ICmpInst>(user)) {
        if(value!=&argument || !compare->isEquality() || !isa<ConstantPointerNull>(
            compare->getOperand(compare->getOperand(0)==value ? 1 : 0)))return false;
        nullable=true;
        continue;
      }
      if(isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)) {
        auto *address=cast<Value>(user);int64_t offset=0;
        if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace() ||
            GetPointerBaseWithConstantOffset(address,offset,layout)!=&argument ||
            offset<0 || uint64_t(offset)>=record->getSizeInBits()/8)return false;
        pending.push_back(address);continue;
      }
      auto *copy=dyn_cast<MemTransferInst>(user);
      if(!copy || copy->getSource()!=value || copy->getDest()==value ||
          !completeRecordRepresentationTransfer(*copy))return false;
      copied=true;
    }
  }
  // Closed required readers, like writers, declare a complete incoming object
  // for stock call checking. This is an ABI obligation, never an LLVM nonnull
  // optimizer fact. Preserve NULL-sensitive readers as nullable interfaces.
  if(required)*required=copied && !nullable;
  return copied;
}
} // namespace ebpfos
