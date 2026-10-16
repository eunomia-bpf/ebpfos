// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <set>

namespace ebpfos {
// A direct compiled caller may retain its containing object as the verifier's
// pointer root. Locate the exact source subobject, not an equal-sized overlay.
// This describes write coordinates only; it supplies no pointer capability.
inline bool embeddedWriterObjectAt(const BTF &image,unsigned outer,unsigned inner,
                                   uint64_t offset,std::set<unsigned> seen={}) {
  outer=image.strip(outer);inner=image.strip(inner);
  auto *type=image.type(outer);auto *member=image.type(inner);
  if(!type || !member || !btf_is_struct(member) || !seen.insert(outer).second)return false;
  if(outer==inner && !offset)return true;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t size=btf__resolve_size(image.data,array->type);
    return size>0 && offset/size<array->nelems &&
        embeddedWriterObjectAt(image,array->type,inner,offset%size,seen);
  }
  if(!btf_is_struct(type) || offset>=type->size)return false;
  unsigned covering=0;bool matches=false;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    auto field=btf_members(type)[i];uint64_t bits=btf_member_bit_offset(type,i);
    int64_t size=btf__resolve_size(image.data,field.type);
    if(size<=0 || offset<bits/8 || offset-bits/8>=uint64_t(size))continue;
    ++covering;
    if(bits%8 || btf_member_bitfield_size(type,i) || bits/8>type->size ||
        uint64_t(size)>type->size-bits/8)continue;
    matches=embeddedWriterObjectAt(image,field.type,inner,offset-bits/8,seen);
  }
  return covering==1 && matches;
}
}
