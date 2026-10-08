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
      [&](uint64_t offset,uint64_t bytes) {return scalarSourceSpan(record,offset,bytes);},
      [](uint64_t,uint64_t) {return false;},
      [&](CallBase &call,Use &use,int64_t offset)->Argument * {
        auto *callee=call.getCalledFunction();
        if(offset || !call.isArgOperand(&use) || call.hasOperandBundles() || !callee ||
            callee->isDeclaration() || callee->isInterposable() || callee->isVarArg())return nullptr;
        unsigned index=call.getArgOperandNo(&use);if(index>=callee->arg_size())return nullptr;
        auto *formal=callee->getArg(index);
        // Exact source record identity and zero offset retain the same fields,
        // qualifiers and extent. Analyze every callee use in the same graph;
        // NULL guards, unknown calls, escapes and pointer fields still fail.
        return writableSourceRecordType(*formal,scalarArgumentSource(*formal))==record ? formal : nullptr;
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
