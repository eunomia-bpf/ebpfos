// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_read_address_cells.h"

namespace ebpfos {
// Describe a complete scalar cell in one source array element. A source
// record or array is a layout, not a pointer capability. Keep annotations,
// overlapping views, padding, bitfields and partial scalar cells excluded.
inline bool sourceScalarReadCell(llvm::DIType *source, uint64_t offset,
    unsigned bits, llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  auto *type=readCellType(source);
  uint64_t width=type ? type->getSizeInBits() : 0;
  if(!width || width%8 || offset>=width/8 || bits/8>width/8-offset ||
      !active.insert(type).second)return false;
  struct Pop { SmallPtrSetImpl<DIType *> &active; DIType *type;
    ~Pop() { active.erase(type); } } pop{active,type};
  if(auto *basic=dyn_cast<DIBasicType>(type)) {
    if(offset || width!=bits)return false;
    switch(basic->getEncoding()) {
    case dwarf::DW_ATE_boolean:case dwarf::DW_ATE_signed:
    case dwarf::DW_ATE_unsigned:case dwarf::DW_ATE_signed_char:
    case dwarf::DW_ATE_unsigned_char:return true;
    default:return false;
    }
  }
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=readCellType(record->getBaseType());
    uint64_t elementBits=element ? element->getSizeInBits() : 0;
    return elementBits && !(elementBits%8) && !(width%elementBits) &&
        sourceScalarReadCell(element,offset%(elementBits/8),bits,active);
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type &&
      record->getTag()!=dwarf::DW_TAG_class_type)return false;
  DIDerivedType *selected=nullptr;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember())continue;
    uint64_t start=member->getOffsetInBits(),length=member->getSizeInBits();
    uint64_t position=offset*8;
    bool overlaps=start<=position ? position-start<length : start-position<bits;
    if(overlaps) {
      if(position<start || bits>length-(position-start))return false;
      if(selected || member->isBitField() || !member->getAnnotations().empty() ||
          start%8 || length%8)return false;
      selected=member;
    }
  }
  return selected && sourceScalarReadCell(selected->getBaseType(),
      offset-selected->getOffsetInBits()/8,bits,active);
}
// A global subprogram's integer index has no caller range at independent
// verification. Preserve that index and its GEP, and check the scalar load
// through the ordinary untrusted reader. Prove the element/cell layout rather
// than inventing an enum restriction or clamping an out-of-range index. The
// reader accepts address bits and returns only bits; it supplies no extent or
// writable authority. The stock verifier still checks all address arithmetic.
inline bool indexedGlobalScalarRead(llvm::LoadInst &load) {
  using namespace llvm;
  auto *integer=dyn_cast<IntegerType>(load.getType());
  if(!integer || load.isAtomic() || load.getPointerAddressSpace())return false;
  unsigned bits=integer->getBitWidth();
  if(bits!=8 && bits!=16 && bits!=32 && bits!=64)return false;
  const auto &layout=load.getModule()->getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return false;
  int64_t tail=0;
  auto *gep=dyn_cast<GetElementPtrInst>(GetPointerBaseWithConstantOffset(
      load.getPointerOperand(),tail,layout));
  if(!gep || gep->getPointerAddressSpace())return false;
  int64_t baseOffset=0;
  auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(
      gep->getPointerOperand(),baseOffset,layout));
  if(!global || baseOffset || !global->hasInitializer() || global->getAddressSpace() ||
      !global->getValueType()->isSized())return false;
  auto bytes=layout.getTypeAllocSize(global->getValueType());
  if(bytes.isScalable())return false;
  MapVector<Value *,APInt> indices;APInt constant(64,0);
  if(!gep->collectOffset(layout,64,indices,constant) || indices.size()!=1 ||
      !indices.front().first->getType()->isIntegerTy() ||
      indices.front().first->getType()->getIntegerBitWidth()>64)return false;
  int64_t offset;
  if(__builtin_add_overflow(tail,constant.getSExtValue(),&offset) || offset<0 ||
      uint64_t(offset)>=bytes.getFixedValue())return false;
  // Leave already bounded map reads alone. This is an analysis of the
  // existing index, never a new clamp or verifier range assumption.
  auto range=writerIndexRange(indices.front().first,*gep);
  int64_t scale=indices.front().second.getSExtValue(),low,high,last;
  if(!range.isEmptySet() && !range.isFullSet() && scale>0 &&
      !__builtin_mul_overflow(range.getSignedMin().getSExtValue(),scale,&low) &&
      !__builtin_add_overflow(low,offset,&low) && low>=0 &&
      !__builtin_mul_overflow(range.getSignedMax().getSExtValue(),scale,&high) &&
      !__builtin_add_overflow(high,offset,&high) && high>=low &&
      !__builtin_add_overflow(high,int64_t(bits/8),&last) &&
      uint64_t(last)<=bytes.getFixedValue())return false;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;global->getDebugInfo(descriptions);
  if(descriptions.empty())return false;
  for(auto *description:descriptions) {
    auto *variable=description->getVariable();
    auto *source=dyn_cast_or_null<DICompositeType>(readCellType(variable->getType()));
    if(!variable->getAnnotations().empty() || description->getExpression()->getNumElements() ||
        !source || source->getTag()!=dwarf::DW_TAG_array_type || source->isForwardDecl() ||
        !source->getAnnotations().empty() || source->getSizeInBits()%8 ||
        source->getSizeInBits()/8!=bytes.getFixedValue())return false;
    auto *element=readCellType(source->getBaseType());
    uint64_t width=element ? element->getSizeInBits() : 0;
    if(!width || width%8 || source->getSizeInBits()%width || scale<=0 ||
        uint64_t(scale)%(width/8))return false;
    SmallPtrSet<DIType *,16> active;
    if(!sourceScalarReadCell(element,uint64_t(offset)%(width/8),bits,active))return false;
  }
  return true;
}
} // namespace ebpfos
