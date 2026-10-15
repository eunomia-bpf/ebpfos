// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <algorithm>
#include <cstdint>

namespace ebpfos {
// Only arrays of scalar values have no intervening pointer, member padding or
// alternate representation. This is a destination-span check, not a stored
// value or all-writer fact. Do not infer it from a record's total byte size.
inline bool scalarArrayElements(const BTF &image,unsigned id) {
  std::set<unsigned> seen;
  for(unsigned depth=0;depth<64;++depth) {
    id=image.strip(id);auto *type=image.type(id);
    if(!type || !seen.insert(id).second)return false;
    if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))
      return btf__resolve_size(image.data,id)>0;
    if(!btf_is_array(type) || !btf_array(type)->nelems ||
        btf__resolve_size(image.data,id)<=0)return false;
    id=btf_array(type)->type;
  }
  return false;
}
// Describe exactly the bytes written by a source scalar operation. Ordinary
// crossed fields, bitfields and padding still refuse. Bitfield writes need
// the existing maskedBitFields source proof, including preserved padding.
inline bool scalarWriteRegion(const BTF &image,unsigned id,uint64_t offset,
                              unsigned bytes,std::set<unsigned> &active,
                              bool scalarArraySpans=false,
                              bool commonScalarUnionSpans=false) {
  id=image.strip(id);auto *type=image.type(id);
  int64_t size=type ? btf__resolve_size(image.data,id) : -1;
  if(!type || !bytes || bytes>8 || size<=0 || offset>=uint64_t(size) ||
      bytes>uint64_t(size)-offset)return false;
  if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))return true;
  if(!active.insert(id).second)return false;
  bool result=false;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t width=btf__resolve_size(image.data,array->type);
    result=width>0 && offset/width<array->nelems && bytes<=uint64_t(width)-offset%width &&
        scalarWriteRegion(image,array->type,offset%width,bytes,active,scalarArraySpans,commonScalarUnionSpans);
    if(!result && scalarArraySpans && width>0 &&
        scalarArrayElements(image,array->type))result=true;
  } else if(btf_is_union(type)) {
    std::set<unsigned> members;
    if(image.scalarStorage(id,members))
      for(unsigned i=0;i<btf_vlen(type) && !result;++i)
        if(!btf_member_bit_offset(type,i) && !btf_member_bitfield_size(type,i))
          result=scalarWriteRegion(image,btf_members(type)[i].type,offset,bytes,active);
    // A pointer elsewhere in a union does not change a common scalar window.
    // Require the exact span to be scalar in every complete alternative;
    // choosing one arm, crossing padding or overwriting a pointer refuses.
    // Load-time destination declarations only: no active-arm or value fact.
    if(!result && commonScalarUnionSpans && btf_vlen(type)) {
      result=true;
      for(unsigned i=0;i<btf_vlen(type) && result;++i) {
        auto field=btf_members(type)[i];
        result=!btf_member_bit_offset(type,i) && !btf_member_bitfield_size(type,i) &&
            scalarWriteRegion(image,field.type,offset,bytes,active,
                scalarArraySpans,commonScalarUnionSpans);
      }
    }
  } else if(btf_is_struct(type)) {
    unsigned overlapping=0;
    uint64_t begin=offset*8,end=begin+bytes*8;
    for(unsigned i=0;i<btf_vlen(type);++i) {
      auto field=btf_members(type)[i];uint64_t start=btf_member_bit_offset(type,i);
      unsigned bits=btf_member_bitfield_size(type,i);
      int64_t width=btf__resolve_size(image.data,field.type);if(width<=0)continue;
      uint64_t finish=start+(bits ? bits : uint64_t(width)*8);
      if(finish<=begin || start>=end)continue;
      ++overlapping;
      if(!bits && !(start%8) && start<=begin && finish>=end)
        result=scalarWriteRegion(image,field.type,offset-start/8,bytes,active,scalarArraySpans,commonScalarUnionSpans);
    }
    result &= overlapping==1;
  }
  active.erase(id);return result;
}
} // namespace ebpfos
