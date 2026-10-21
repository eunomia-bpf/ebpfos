// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_record_arguments.h"
#include "writable_scalar_arguments.h"
#include "source_pointer_storage.h"
#include "numeric_union_storage.h"
#include "writable_byte_arguments.h"
#include "../component_link/unit_types.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include <optional>

namespace ebpfos {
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
      if(unit>bits || unit%8)return false;
      width=std::min(width,bits-unit);
      if(start<unit || start-unit>=width || size>width-(start-unit))return false;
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
  if(record->getTag()==dwarf::DW_TAG_union_type) {
    // A masked integer storage unit is numeric only when every alternative
    // covers the same bytes with mutable scalar fields or bitfield units.
    // Keep all source masks and accesses; infer no active union member.
    bool alternative=false;
    for(DINode *node:record->getElements()) {
      auto *member=dyn_cast<DIDerivedType>(node);
      if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
      if(member->isStaticMember())continue;
      uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
      if(member->isBitField() || !member->getAnnotations().empty() ||
          start%8 || !size || size%8 || offset<start/8 ||
          offset-start/8>=size/8 || bytes>size/8-(offset-start/8))return false;
      uint64_t within=offset-start/8;
      if(!scalarSourceSpan(member->getBaseType(),within,bytes) &&
          !scalarBitfieldStorageSpan(member->getBaseType(),within,bytes))return false;
      alternative=true;
    }
    return alternative;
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
  // Structs and unions use the same complete-object ABI. The access walk
  // still checks every intersecting union alternative and source qualifier.
  if(!record || (record->getTag()!=dwarf::DW_TAG_structure_type &&
      record->getTag()!=dwarf::DW_TAG_union_type) || record->isForwardDecl() ||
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
  if(!offset) {
    std::set<std::pair<DIType *,DIType *>> seen;
    if(component_link::sameSourceType(record,wanted,seen))return true;
  }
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
static inline bool writableSourceRecordArgument(llvm::Argument &argument,llvm::DIType *source,
    bool optional=false,std::function<bool(llvm::Value *)> defaultObject={},
    bool scalarStorageOnly=false,bool allowNullSlots=false) {
  using namespace llvm;
  auto *record=writableSourceRecordType(argument,source);if(!record)return false;
  uint64_t bytes=record->getSizeInBits()/8;
  // Required ABI survives one-body extraction; stock verification checks each
  // original body and requires the actual complete writable object at calls.
  // This is not an optimizer fact or a substitute for callee verification.
  auto contract=argument.getParent()->getAttributes().getParamAttr(
      argument.getArgNo(),"ebpfos.record.writer.extent");
  // Prototype recovery can request the stricter scalar-only walk. A retained
  // complete-record extent does not establish that restricted access graph.
  if(!optional && !scalarStorageOnly && contract.isStringAttribute() && contract.getValueAsString()==std::to_string(bytes))return true;
  return boundedRecordWriterView(argument,
      [&](uint64_t offset,uint64_t bytes) {
        return scalarSourceSpan(record,offset,bytes) || scalarBitfieldStorageSpan(record,offset,bytes) ||
            numericUnionStorageSpan(record,offset,bytes);
      },
      [&](uint64_t offset,uint64_t bytes) {
        return !scalarStorageOnly && pointerSourceSpan(record,offset,bytes,
            argument.getParent()->getParent()->getDataLayout().getPointerSize(0));
      },
      [&](CallBase &call,Use &use,int64_t offset)->Argument * {
        auto *callee=call.getCalledFunction();
        if(offset<0 || !call.isArgOperand(&use) || call.hasOperandBundles() || !callee ||
            callee->isInterposable() || callee->isVarArg())return nullptr;
        unsigned index=call.getArgOperandNo(&use);if(index>=callee->arg_size())return nullptr;
        auto *formal=callee->getArg(index);
        // Exact declared subobjects retain their source fields, qualifiers and
        // extent. Analyze every callee use against the original caller object;
        // NULL guards, unknown calls, escapes and pointer fields still fail.
        if(closedReadArgumentCall(call,use)) {
          auto *source=callee->isDeclaration() ? declarationArgumentSource(call,use) :
              scalarArgumentSource(*formal,true);
          auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
          if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
              pointer->getSizeInBits()!=64 || pointer->getDWARFAddressSpace() ||
              !pointer->getAnnotations().empty())return nullptr;
          // Const qualifies only this callee view. All record members and
          // ownership/address-space annotations still match exactly; the
          // complete read graph has independently excluded writes and escapes.
          auto *pointee=pointer->getBaseType();
          while(auto *type=dyn_cast_or_null<DIDerivedType>(pointee)) {
            unsigned tag=type->getTag();
            if(!type->getAnnotations().empty() ||
                (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
                 tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))break;
            pointee=type->getBaseType();
          }
          auto *child=dyn_cast_or_null<DICompositeType>(pointee);
          return child && mutableRecordSubobject(record,uint64_t(offset),child) ? formal : nullptr;
        }
        auto *source=callee->isDeclaration() ? requiredWriterDeclarationSource(call,use) :
            scalarArgumentSource(*formal,false,true);
        if(auto *child=writableSourceRecordType(*formal,source); child &&
            mutableRecordSubobject(record,uint64_t(offset),child)) {
          if(!callee->isDeclaration())return formal;
          auto contract=callee->getAttributes().getParamAttr(index,"ebpfos.record.writer.extent");
          uint64_t extent=requiredWriterDeclarationExtent(call,use);
          return extent && contract.isStringAttribute() &&
              contract.getValueAsString()==std::to_string(child->getSizeInBits()/8) &&
              extent==child->getSizeInBits()/8 ? formal : nullptr;
        }
        if(callee->isDeclaration())return nullptr;
        // A scalar member remains part of the caller's complete record. The
        // real callee must independently have a closed one-scalar writer
        // graph; its exact extent must fit mutable scalar storage here. Do
        // not grant this view to pointer slots, bitfields, optional outputs,
        // escapes, unresolved calls or accesses outside that scalar object.
        uint64_t extent=writableScalarExtent(*formal,source);
        if(extent && scalarSourceSpan(record,uint64_t(offset),extent) &&
            writableScalarArgument(*formal,source))return formal;
        // A defined byte/void writer can consume numeric bytes of this source
        // record without pretending to be its nominal record type. Check the
        // actual callee graph and every access again against the caller's
        // mutable scalar storage. Preserve complete typed-array requirements
        // after byte-output ABI lowering; unknown declarations grant nothing.
        auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
        if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
            pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty())return nullptr;
        auto *view=mutableStorageType(pointer->getBaseType());
        if(auto *array=dyn_cast_or_null<DICompositeType>(view);
            array && array->getTag()==dwarf::DW_TAG_array_type)
          view=mutableStorageType(array->getBaseType());
        auto *byte=dyn_cast_or_null<DIBasicType>(view);
        if(pointer->getBaseType() && (!byte || byte->getSizeInBits()!=8 ||
            (byte->getEncoding()!=dwarf::DW_ATE_unsigned_char &&
             byte->getEncoding()!=dwarf::DW_ATE_signed_char)))return nullptr;
        extent=writableByteExtent(*formal,source,true);
        return extent && scalarSourceSpan(record,uint64_t(offset),extent) ? formal : nullptr;
      },
      [&](uint64_t offset,uint64_t bytes) {
        // Full-slot NULL stores erase representation only. Live pointer
        // copies and pointee reads still require pointerSpan above.
        return (!scalarStorageOnly || allowNullSlots) && pointerSourceSpan(record,offset,bytes,
            argument.getParent()->getParent()->getDataLayout().getPointerSize(0),true);
      },optional,defaultObject,
      [&](uint64_t offset,uint64_t bytes) {
        // Complete unowned address slots can be read numerically or receive
        // closed incoming address observations. Actual users must stay bits;
        // this grants no pointer capability, atomic access or owned/RCU slot.
        return scalarStorageOnly && pointerSourceSpan(record,offset,bytes,
            argument.getParent()->getParent()->getDataLayout().getPointerSize(0));
      },
      [&](uint64_t offset,uint64_t bytes) {
        // A closed in-object link stays within the same allocation and cannot
        // extend its lifetime. Every use and target remains source-checked;
        // loaded pointers, external values and owned slots still fail.
        return scalarStorageOnly && pointerSourceSpan(record,offset,bytes,
            argument.getParent()->getParent()->getDataLayout().getPointerSize(0));
      });
}
// A source container_of view may extend beyond its declared member pointee.
// Retained value descriptions identify the enclosing record and displacement;
// its actual mutable member must have the original source type. This describes
// a required suffix of that allocation, without inventing native identity or
// access before the incoming member address.
struct EnclosingWriterView {
  llvm::DICompositeType *record=nullptr;
  uint64_t memberOffset=0;
  uint64_t extent() const {return record->getSizeInBits()/8-memberOffset;}
};
inline std::optional<int64_t> sourceViewDisplacement(llvm::DIExpression *expression) {
  using namespace llvm;
  if(!expression)return std::nullopt;
  auto ops=expression->getElements();int64_t offset=0;
  for(unsigned i=0;i<ops.size();) {
    if(ops[i]==dwarf::DW_OP_stack_value)return i+1==ops.size() ? std::optional<int64_t>(offset) : std::nullopt;
    if(ops[i]==dwarf::DW_OP_plus_uconst && i+1<ops.size() && ops[i+1]<=INT64_MAX) {
      if(__builtin_add_overflow(offset,int64_t(ops[i+1]),&offset))return std::nullopt;
      i+=2;continue;
    }
    if(ops[i]==dwarf::DW_OP_constu && i+2<ops.size() && ops[i+1]<=INT64_MAX) {
      bool overflow;
      if(ops[i+2]==dwarf::DW_OP_minus)overflow=__builtin_sub_overflow(offset,int64_t(ops[i+1]),&offset);
      else if(ops[i+2]==dwarf::DW_OP_plus)overflow=__builtin_add_overflow(offset,int64_t(ops[i+1]),&offset);
      else return std::nullopt;
      if(overflow)return std::nullopt;
      i+=3;continue;
    }
    return std::nullopt; // Fragments, dereferences, conversions and unknown ops.
  }
  return offset;
}
inline std::optional<EnclosingWriterView> sourceEnclosingWriterView(
    llvm::Argument &argument,llvm::DIType *source) {
  using namespace llvm;
  auto *member=writableSourceRecordType(argument,source);if(!member)return std::nullopt;
  auto *scope=argument.getParent()->getSubprogram();
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  std::optional<EnclosingWriterView> found;bool conflict=false;
  auto observe=[&](DILocalVariable *variable,DIExpression *expression,Value *value) {
    if(variable->getArg() || !variable->getAnnotations().empty() ||
        variable->getScope()->getSubprogram()!=scope)return;
    auto *record=writableSourceRecordType(argument,variable->getType());
    if(!record || record==member || record->getSizeInBits()/8>UINT32_MAX)return;
    auto displacement=sourceViewDisplacement(expression);if(!displacement)return;
    int64_t offset=0;
    if(!value || !value->getType()->isPointerTy() ||
        GetPointerBaseWithConstantOffset(value,offset,layout)!=&argument ||
        __builtin_add_overflow(offset,*displacement,&offset) || offset>0 || offset==INT64_MIN)return;
    uint64_t start=uint64_t(-offset);
    if(!mutableRecordSubobject(record,start,member) ||
        record->getSizeInBits()/8-start<=member->getSizeInBits()/8)return;
    if(found && (found->record!=record || found->memberOffset!=start))conflict=true;
    else found=EnclosingWriterView{record,start};
  };
  for(Instruction &instruction:instructions(argument.getParent())) {
    if(auto *value=dyn_cast<DbgValueInst>(&instruction);value && value->getNumVariableLocationOps()==1)
      observe(value->getVariable(),value->getExpression(),value->getValue());
    for(DPValue &value:instruction.getDbgValueRange())
      if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
        observe(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0));
  }
  return conflict ? std::nullopt : found;
}
inline uint64_t writableEnclosingRecordExtent(llvm::Argument &argument,llvm::DIType *source) {
  auto view=sourceEnclosingWriterView(argument,source);if(!view)return 0;
  auto contract=argument.getParent()->getAttributes().getParamAttr(
      argument.getArgNo(),"ebpfos.enclosing.writer.extent");
  if(contract.isStringAttribute() && contract.getValueAsString()==std::to_string(view->extent()))return view->extent();
  bool written=boundedRecordWriterView(argument,
      [&](uint64_t offset,uint64_t bytes) {
        return offset<view->extent() && bytes<=view->extent()-offset &&
            (scalarSourceSpan(view->record,offset+view->memberOffset,bytes) ||
             scalarBitfieldStorageSpan(view->record,offset+view->memberOffset,bytes));
      },
      [&](uint64_t offset,uint64_t bytes) {
        return offset<view->extent() && bytes<=view->extent()-offset &&
            pointerSourceSpan(view->record,offset+view->memberOffset,bytes,
                argument.getParent()->getParent()->getDataLayout().getPointerSize(0));
      });
  return written ? view->extent() : 0;
}
inline unsigned markRecordWriterContracts(llvm::Module &module) {
  llvm::SmallVector<std::pair<llvm::Argument *,uint64_t>,16> writers,enclosing;
  for(llvm::Function &function:module) {
    if(function.isDeclaration())continue;
    for(llvm::Argument &argument:function.args()) {
      auto *source=scalarArgumentSource(argument);
      if(writableSourceRecordArgument(argument,source))
        writers.push_back({&argument,writableSourceRecordType(argument,source)->getSizeInBits()/8});
      else if(uint64_t extent=writableEnclosingRecordExtent(argument,source))
        enclosing.push_back({&argument,extent});
    }
  }
  for(auto [argument,bytes]:writers)
    argument->addAttr(llvm::Attribute::get(module.getContext(),
        "ebpfos.record.writer.extent",std::to_string(bytes)));
  for(auto [argument,bytes]:enclosing)
    argument->addAttr(llvm::Attribute::get(module.getContext(),
        "ebpfos.enclosing.writer.extent",std::to_string(bytes)));
  return writers.size()+enclosing.size();
}
} // namespace ebpfos
