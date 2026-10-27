// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_data.h"

namespace ebpfos::native_set {
// Only gaps between complete, nonoverlapping C record members are padding.
// Treat each member's entire extent as live, including unions and nested
// records. No union alternative or missing type description establishes a gap.
inline bool nativePublicRecordPaddingByte(const llvm::GlobalVariable &object,uint64_t offset) {
 using namespace llvm;
 auto *source=nativeDataSource(const_cast<GlobalVariable &>(object));
 DIType *type=source?source->getType():nullptr;std::set<DIType *> seen;
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(!seen.insert(type).second || !derived->getAnnotations().empty() ||
     (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return false;
  type=derived->getBaseType();
 }
 auto *record=dyn_cast_or_null<DICompositeType>(type);
 if(!record || record->getTag()!=dwarf::DW_TAG_structure_type ||
    record->isForwardDecl() || !record->getAnnotations().empty() ||
    record->getElements().empty() || !object.getValueType()->isSized())return false;
 auto size=object.getParent()->getDataLayout().getTypeAllocSize(object.getValueType());
 if(size.isScalable() || size.getFixedValue()>UINT64_MAX/8 || offset>=size.getFixedValue() ||
    record->getSizeInBits()!=size.getFixedValue()*8)return false;
 uint64_t begin=offset*8,end=begin+8,cursor=0;bool gap=true;
 for(auto *element:record->getElements()) {
  auto *member=dyn_cast<DIDerivedType>(element);
  if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
     !member->getBaseType() || !member->getSizeInBits())return false;
  uint64_t at=member->getOffsetInBits(),bits=member->getSizeInBits();
  if(at<cursor || at>record->getSizeInBits() || bits>record->getSizeInBits()-at)return false;
  cursor=at+bits;
  if(at<end && cursor>begin)gap=false;
 }
 return gap;
}

// Offsets follow the actual LLVM aggregate layout, not a source field index.
inline std::optional<uint64_t> nativeInitializerElementOffset(const llvm::Constant &parent,
 unsigned index,const llvm::DataLayout &layout) {
 using namespace llvm;
 if(auto *array=dyn_cast<ArrayType>(parent.getType())) {
  auto *element=array->getElementType();
  if(index>=array->getNumElements() || !element->isSized())return {};
  auto stride=layout.getTypeAllocSize(element);
  if(stride.isScalable() || (stride.getFixedValue() && index>UINT64_MAX/stride.getFixedValue()))return {};
  return index*stride.getFixedValue();
 }
 auto *record=dyn_cast<StructType>(parent.getType());
 if(!record || !record->isSized() || index>=record->getNumElements())return {};
 return layout.getStructLayout(record)->getElementOffset(index);
}

inline bool sameNativePublicPaddingByte(const llvm::Constant *a,const llvm::Constant *b,
 const llvm::GlobalVariable &source,const llvm::GlobalVariable &original,
 uint64_t sourceOffset,uint64_t originalOffset) {
 using namespace llvm;
 return a && b && a->getType()->isIntegerTy(8) && b->getType()->isIntegerTy(8) &&
  isa<UndefValue>(a) && !isa<PoisonValue>(a) && isa<UndefValue>(b) && !isa<PoisonValue>(b) &&
  nativePublicRecordPaddingByte(source,sourceOffset) &&
  nativePublicRecordPaddingByte(original,originalOffset);
}
} // namespace ebpfos::native_set
