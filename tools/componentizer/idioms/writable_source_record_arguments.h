// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_record_arguments.h"
#include "writable_scalar_arguments.h"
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
  // A complete mutable scalar-only aggregate has no pointer representations
  // or qualified members. Its padding is ordinary numeric storage too. Keep
  // the original byte operations and extent; initialized caller bytes and
  // bounds remain stock obligations. Mixed pointer, const and tagged records
  // still require the exact member proofs below.
  if(scalarSourceStorage(type))return true;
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
  return false; // Mixed-record padding and pointer representations grant none.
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
// C bitfield reads and masked writes address their integer storage unit. The
// source metadata records that unit separately from the field's bit width.
// Keep the access and mask intact; unused bits in the unit carry no pointer
// authority. Any overlapping pointer, const or annotated member excludes it.
inline bool scalarBitfieldStorageSpan(llvm::DIType *type,uint64_t offset,uint64_t bytes) {
  using namespace llvm;
  type=mutableStorageType(type);
  uint64_t bits=type ? type->getSizeInBits() : 0;
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && scalarBitfieldStorageSpan(element,offset%(width/8),bytes);
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  uint64_t begin=offset*8,end=(offset+bytes)*8;bool covered=false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember())continue;
    auto *base=mutableStorageType(member->getBaseType());
    uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
    if(!size && base)size=base->getSizeInBits();
    if(member->isBitField()) {
      auto *storage=dyn_cast_or_null<ConstantInt>(member->getStorageOffsetInBits());
      uint64_t width=base ? base->getSizeInBits() : 0;
      bool numeric=member->getAnnotations().empty() && scalarSourceStorage(base) &&
          (width==8 || width==16 || width==32 || width==64);
      if(start<end && size && begin<start+size && !numeric)return false;
      if(!numeric || !storage || storage->getValue().getActiveBits()>64)continue;
      uint64_t unit=storage->getZExtValue();
      if(unit>bits || width>bits-unit)width=bits>unit ? bits-unit : 0;
      if(size && start>=unit && start-unit<width && size<=width-(start-unit) &&
          begin>=unit && end-unit<=width)covered=true;
    } else {
      if(start%8 || size%8)return false;
      if(start>=end || !size || begin>=start+size)continue;
      if(!member->getAnnotations().empty())return false;
      uint64_t first=std::max(begin,start),last=std::min(end,start+size);
      if(!scalarSourceSpan(base,(first-start)/8,(last-first)/8) &&
          !scalarBitfieldStorageSpan(base,(first-start)/8,(last-first)/8))return false;
      if(begin>=start && end-start<=size &&
          scalarBitfieldStorageSpan(base,(begin-start)/8,bytes))covered=true;
    }
  }
  return covered;
}
inline llvm::DICompositeType *writableSourceRecordType(llvm::Argument &argument,llvm::DIType *source) {
  using namespace llvm;
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return nullptr;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || !pointer->getAnnotations().empty() ||
      pointer->getSizeInBits()!=argument.getParent()->getParent()->getDataLayout().getPointerSizeInBits(0))return nullptr;
  auto *record=dyn_cast_or_null<DICompositeType>(mutableStorageType(pointer->getBaseType()));
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
      !record->getAnnotations().empty() || !record->getSizeInBits() || record->getSizeInBits()%8)return nullptr;
  return record;
}
// Exact mutable source subobjects retain their declared layout and extent.
// No cast to a different layout, union alternative, pointer indirection or
// access into padding may establish a forwarded writer view.
inline bool mutableRecordSubobject(llvm::DIType *type,uint64_t offset,
                                   llvm::DICompositeType *wanted) {
  using namespace llvm;
  type=mutableStorageType(type);
  auto *record=dyn_cast_or_null<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
      !record->getSizeInBits() || record->getSizeInBits()%8 ||
      offset>=record->getSizeInBits()/8 ||
      wanted->getSizeInBits()/8>record->getSizeInBits()/8-offset)return false;
  if(!offset && record==wanted)return true;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=mutableStorageType(record->getBaseType());
    uint64_t bits=element ? element->getSizeInBits() : 0;
    return bits && !(bits%8) && mutableRecordSubobject(element,offset%(bits/8),wanted);
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() ||
        member->getOffsetInBits()%8 || !member->getSizeInBits() || member->getSizeInBits()%8)continue;
    uint64_t start=member->getOffsetInBits()/8,size=member->getSizeInBits()/8;
    if(offset>=start && offset-start<size &&
        wanted->getSizeInBits()/8<=size-(offset-start) &&
        mutableRecordSubobject(member->getBaseType(),offset-start,wanted))return true;
  }
  return false;
}
inline bool writableSourceRecordArgument(llvm::Argument &argument,llvm::DIType *source) {
  using namespace llvm;
  auto *record=writableSourceRecordType(argument,source);if(!record)return false;
  uint64_t bytes=record->getSizeInBits()/8;
  // Required ABI survives one-body extraction; stock verification checks each
  // original body and requires the actual complete writable object at calls.
  // This is not an optimizer fact or a substitute for callee verification.
  auto contract=argument.getParent()->getAttributes().getParamAttr(
      argument.getArgNo(),"ebpfos.record.writer.extent");
  if(contract.isStringAttribute() && contract.getValueAsString()==std::to_string(bytes))return true;
  return boundedRecordWriterView(argument,
      [&](uint64_t offset,uint64_t bytes) {
        return scalarSourceSpan(record,offset,bytes) || scalarBitfieldStorageSpan(record,offset,bytes);
      },
      [&](uint64_t offset,uint64_t bytes) {
        return pointerSourceSpan(record,offset,bytes,
            argument.getParent()->getParent()->getDataLayout().getPointerSize(0));
      },
      [&](CallBase &call,Use &use,int64_t offset)->Argument * {
        auto *callee=call.getCalledFunction();
        if(offset<0 || !call.isArgOperand(&use) || call.hasOperandBundles() || !callee ||
            callee->isDeclaration() || callee->isInterposable() || callee->isVarArg())return nullptr;
        unsigned index=call.getArgOperandNo(&use);if(index>=callee->arg_size())return nullptr;
        auto *formal=callee->getArg(index);
        // Exact declared subobjects retain their source fields, qualifiers and
        // extent. Analyze every callee use against the original caller object;
        // NULL guards, unknown calls, escapes and pointer fields still fail.
        auto *source=scalarArgumentSource(*formal);
        if(auto *child=writableSourceRecordType(*formal,source); child &&
            mutableRecordSubobject(record,uint64_t(offset),child))return formal;
        // A scalar member remains part of the caller's complete record. The
        // real callee must independently have a closed one-scalar writer
        // graph; its exact extent must fit mutable scalar storage here. Do
        // not grant this view to pointer slots, bitfields, optional outputs,
        // escapes, unresolved calls or accesses outside that scalar object.
        uint64_t extent=writableScalarExtent(*formal,source);
        return extent && scalarSourceSpan(record,uint64_t(offset),extent) &&
            writableScalarArgument(*formal,source) ? formal : nullptr;
      });
}
inline unsigned markRecordWriterContracts(llvm::Module &module) {
  llvm::SmallVector<std::pair<llvm::Argument *,uint64_t>,16> writers;
  for(llvm::Function &function:module) {
    if(function.isDeclaration())continue;
    for(llvm::Argument &argument:function.args()) {
      auto *source=scalarArgumentSource(argument);
      if(writableSourceRecordArgument(argument,source))
        writers.push_back({&argument,writableSourceRecordType(argument,source)->getSizeInBits()/8});
    }
  }
  for(auto [argument,bytes]:writers)
    argument->addAttr(llvm::Attribute::get(module.getContext(),
        "ebpfos.record.writer.extent",std::to_string(bytes)));
  return writers.size();
}
} // namespace ebpfos
