// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include <optional>

namespace component_link {
// BTF producers can coalesce fixed C array dimensions differently. Detect
// that representation difference only after the complete parameter layout
// has matched. This supplies no new element type, byte extent or capability.
inline std::optional<bool> nativeArrayShapeDifference(ebpfos::ImageTypes &types,unsigned id,
    llvm::DIType *source,bool outer=true,
    std::set<std::pair<unsigned,llvm::DIType *>> *visited=nullptr) {
  using namespace llvm;
  std::set<std::pair<unsigned,DIType *>> local;
  if(!visited)visited=&local;
  if(!id || !source || !visited->insert({id,source}).second)return false;
  auto *native=types.image.type(id);
  auto *derived=dyn_cast<DIDerivedType>(source);
  if(btf_is_typedef(native))return nativeArrayShapeDifference(types,native->type,
      derived && derived->getTag()==dwarf::DW_TAG_typedef ? derived->getBaseType():source,
      outer,visited);
  if(derived && derived->getTag()==dwarf::DW_TAG_typedef)
    return nativeArrayShapeDifference(types,id,derived->getBaseType(),outer,visited);
  if(btf_is_const(native) || btf_is_volatile(native) || btf_is_restrict(native))
    return derived ? nativeArrayShapeDifference(types,native->type,derived->getBaseType(),outer,visited):std::nullopt;
  if(btf_is_ptr(native))
    return outer && derived ? nativeArrayShapeDifference(types,native->type,derived->getBaseType(),false,visited):false;
  auto *record=dyn_cast<DICompositeType>(source);
  if(!record)return false;
  if(btf_is_array(native)) {
    SmallVector<uint64_t,4> actual,expected;
    DIType *leaf=source;
    SmallPtrSet<DIType *,8> arrays;
    while(auto *array=dyn_cast_or_null<DICompositeType>(leaf)) {
      if(array->getTag()!=dwarf::DW_TAG_array_type)break;
      if(!arrays.insert(array).second || array->getElements().empty() ||
          !array->getAnnotations().empty())return std::nullopt;
      for(auto *element:array->getElements()) {
        auto *range=dyn_cast_or_null<DISubrange>(element);
        auto *count=range ? range->getCount().dyn_cast<ConstantInt *>():nullptr;
        if(!count || count->getValue().isNegative() || count->isZero() ||
            count->getValue().getActiveBits()>32)return std::nullopt;
        auto *lower=mdconst::dyn_extract_or_null<ConstantInt>(range->getRawLowerBound());
        if((range->getRawLowerBound() && (!lower || !lower->isZero())) ||
            range->getRawUpperBound() || range->getRawStride())return std::nullopt;
        actual.push_back(count->getZExtValue());
      }
      leaf=array->getBaseType();
    }
    unsigned element=id;std::set<unsigned> nativeArrays;
    while(auto *array=types.image.type(element)) {
      if(!btf_is_array(array))break;
      if(!nativeArrays.insert(element).second || !btf_array(array)->nelems)return std::nullopt;
      expected.push_back(btf_array(array)->nelems);element=btf_array(array)->type;
    }
    auto nested=nativeArrayShapeDifference(types,element,leaf,false,visited);
    return nested ? std::optional<bool>(actual!=expected || *nested):std::nullopt;
  }
  if(!btf_is_struct(native) && !btf_is_union(native))return false;
  unsigned index=0;bool different=false;
  for(auto *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember())continue;
    if(index>=btf_vlen(native))return std::nullopt;
    auto field=nativeArrayShapeDifference(types,btf_members(native)[index++].type,
        member->getBaseType(),false,visited);
    if(!field)return std::nullopt;
    different|=*field;
  }
  return different;
}
inline bool nativeArrayShapeMismatch(ebpfos::ImageTypes &types,unsigned id,llvm::DIType *source) {
  auto difference=nativeArrayShapeDifference(types,id,source);
  return difference && *difference;
}
}
