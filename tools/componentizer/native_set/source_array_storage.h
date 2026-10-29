// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/IR/DIBuilder.h"
#include <optional>

namespace ebpfos::native_set {
struct SourceStorageType { unsigned kind,count=0; std::string name;
  bool operator==(const SourceStorageType &other)const {
    return kind==other.kind && count==other.count && name==other.name;
  }
};
struct SourceArrayStorage {
  llvm::Type *storage,*elementStorage;
  llvm::DIType *description,*elementDescription;
  std::vector<SourceStorageType> shape;
};
// An extern array's element comes from C. Its unspecified outer bound comes
// from the actual ELF allocation; an explicit bound must agree with it.
inline std::optional<SourceArrayStorage> sourceArrayStorage(llvm::Type *physical,
    llvm::DIType *source,uint64_t bytes,const llvm::DataLayout &layout,llvm::DIBuilder &debug) {
  using namespace llvm;
  if(!bytes || bytes>UINT32_MAX)return {};
  std::vector<DIDerivedType *> modifiers;SmallPtrSet<DIType *,8> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=derived->getTag();
    if(!seen.insert(source).second || !derived->getAnnotations().empty() ||
       (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return {};
    modifiers.push_back(derived);source=derived->getBaseType();
  }
  auto *array=dyn_cast_or_null<DICompositeType>(source);
  if(!array || array->getTag()!=dwarf::DW_TAG_array_type ||
      !array->getAnnotations().empty() || array->getElements().empty() ||
      (array->getFlags()&DINode::FlagVector))return {};
  std::vector<uint64_t> counts;Type *leaf=physical;
  for(auto *node:array->getElements()) {
    auto *range=dyn_cast<DISubrange>(node);auto *storage=dyn_cast<ArrayType>(leaf);
    auto *count=range?range->getCount().dyn_cast<ConstantInt *>():nullptr;
    auto lower=range?range->getLowerBound():DISubrange::BoundType();
    auto *zero=lower.dyn_cast<ConstantInt *>();
    if(!storage || !range || !count || (!lower.isNull() && (!zero || !zero->isZero())) ||
       !range->getUpperBound().isNull() || !range->getStride().isNull())return {};
    bool incomplete=count->isMinusOne() || count->isZero();
    if((incomplete && !counts.empty()) || (!incomplete &&
        (count->isNegative() || count->getValue().getActiveBits()>32)))return {};
    uint64_t n=incomplete?0:count->getZExtValue();
    if(storage->getNumElements()!=n && (!counts.empty() || storage->getNumElements()))return {};
    counts.push_back(n);leaf=storage->getElementType();
  }
  if(!leaf->isSized())return {};
  auto width=layout.getTypeAllocSize(leaf);
  if(width.isScalable() || !width.getFixedValue())return {};
  uint64_t stride=width.getFixedValue();
  for(unsigned i=1;i<counts.size();++i)
    if(__builtin_mul_overflow(stride,counts[i],&stride))return {};
  if(!stride || bytes%stride)return {};
  uint64_t outer=bytes/stride;
  if(!outer || outer>UINT32_MAX || (counts[0] && counts[0]!=outer) ||
      (array->getSizeInBits() && array->getSizeInBits()!=bytes*8))return {};
  counts[0]=outer;DIType *complete=array->getBaseType();
  Type *storage=leaf;std::vector<SourceStorageType> shape;uint64_t bits=width.getFixedValue()*8;
  for(auto i=counts.rbegin();i!=counts.rend();++i) {
    bits*=*i;
    complete=debug.createArrayType(bits,i+1==counts.rend()?array->getAlignInBits():0,complete,
        debug.getOrCreateArray({debug.getOrCreateSubrange(0,*i)}));
    storage=ArrayType::get(storage,*i);shape.push_back({BTF_KIND_ARRAY,unsigned(*i),{}});
  }
  for(auto i=modifiers.rbegin();i!=modifiers.rend();++i) {
    auto *d=*i;unsigned kind=d->getTag()==dwarf::DW_TAG_typedef?BTF_KIND_TYPEDEF:
        d->getTag()==dwarf::DW_TAG_const_type?BTF_KIND_CONST:
        d->getTag()==dwarf::DW_TAG_volatile_type?BTF_KIND_VOLATILE:BTF_KIND_RESTRICT;
    shape.push_back({kind,0,d->getName().str()});
    complete=DIDerivedType::get(d->getContext(),d->getTag(),d->getName(),d->getFile(),
        d->getLine(),d->getScope(),complete,d->getSizeInBits(),d->getAlignInBits(),
        d->getOffsetInBits(),d->getDWARFAddressSpace(),d->getFlags(),d->getExtraData(),d->getAnnotations());
  }
  return SourceArrayStorage{storage,leaf,complete,array->getBaseType(),std::move(shape)};
}
} // namespace ebpfos::native_set
