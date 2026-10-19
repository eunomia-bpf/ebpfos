// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <algorithm>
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
// Splitting a zero fill into ordinary words must not create a partial pointer
// representation in any union alternative. Check all intersecting pointer
// cells, without choosing an active arm or granting a stored-pointer fact.
inline bool completeZeroPointerWords(const BTF &image,unsigned id,
    uint64_t offset,unsigned bytes,unsigned depth=0) {
  if(depth>64)return false;
  id=image.strip(id);auto *type=image.type(id);
  int64_t size=type?btf__resolve_size(image.data,id):-1;
  if(!type || !bytes || size<=0 || offset>=uint64_t(size) ||
      bytes>uint64_t(size)-offset)return false;
  if(btf_is_ptr(type))return !offset && bytes==uint64_t(size);
  if(btf_is_int(type)||btf_is_enum(type)||btf_is_enum64(type))return true;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t stride=btf__resolve_size(image.data,array->type);
    if(stride<=0 || !array->nelems)return false;
    uint64_t at=offset,end=offset+bytes;
    while(at<end) {
      if(at/stride>=array->nelems)return false;
      unsigned part=std::min<uint64_t>(end-at,stride-at%stride);
      if(!completeZeroPointerWords(image,array->type,at%stride,part,depth+1))return false;
      at+=part;
    }
    return true;
  }
  if(!btf_is_struct(type) && !btf_is_union(type))return false;
  uint64_t end=offset+bytes;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    auto member=btf_members(type)[i];uint64_t bits=btf_member_bit_offset(type,i);
    unsigned bitfield=btf_member_bitfield_size(type,i);
    uint64_t start=bits/8;if(start>=end)continue;
    int64_t width=btf__resolve_size(image.data,member.type);
    if(width<=0)return false;
    uint64_t finish=(bits+(bitfield?bitfield:uint64_t(width)*8)+7)/8;
    if(finish<=offset || start>=end)continue;
    if(bitfield || bits%8) {
      auto *leaf=image.type(image.strip(member.type));
      if(!leaf || !(btf_is_int(leaf)||btf_is_enum(leaf)||btf_is_enum64(leaf)))return false;
      continue;
    }
    uint64_t first=std::max(offset,start),last=std::min(end,finish);
    if(!completeZeroPointerWords(image,member.type,first-start,last-first,depth+1))return false;
  }
  return true;
}
} // namespace ebpfos
