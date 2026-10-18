// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <set>

namespace ebpfos {
// A source integer or pointer store can write a union's representation without proving
// which alternative is live. Describe its exact bytes only. L1 still walks
// that same union and checks stored pointer values, partial-pointer accesses,
// address spaces, lifetime and read-side contracts. In particular, this is
// never an all-writer, scalar-only or active-alternative fact for a reader.
inline bool unionRepresentationWrite(const BTF &image,unsigned id,
    uint64_t offset,unsigned bytes,std::set<unsigned> active={}) {
  id=image.strip(id);auto *type=image.type(id);
  int64_t size=type?btf__resolve_size(image.data,id):-1;
  if(!type || !bytes || bytes>8 || size<=0 || offset>=uint64_t(size) ||
      bytes>uint64_t(size)-offset || !active.insert(id).second)return false;
  if(btf_is_union(type))return btf_vlen(type)!=0;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t width=btf__resolve_size(image.data,array->type);
    return width>0 && offset/width<array->nelems && bytes<=uint64_t(width)-offset%width &&
        unionRepresentationWrite(image,array->type,offset%width,bytes,active);
  }
  if(!btf_is_struct(type))return false;
  unsigned overlaps=0;bool result=false;
  uint64_t begin=offset*8,end=begin+bytes*8;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    auto member=btf_members(type)[i];uint64_t start=btf_member_bit_offset(type,i);
    unsigned bits=btf_member_bitfield_size(type,i);
    int64_t width=btf__resolve_size(image.data,member.type);
    if(width<=0)continue;
    uint64_t finish=start+(bits?bits:uint64_t(width)*8);
    if(finish<=begin || start>=end)continue;
    ++overlaps;
    if(!bits && !(start%8) && start<=begin && finish>=end)
      result=unionRepresentationWrite(image,member.type,offset-start/8,bytes,active);
  }
  return overlaps==1 && result;
}
} // namespace ebpfos
