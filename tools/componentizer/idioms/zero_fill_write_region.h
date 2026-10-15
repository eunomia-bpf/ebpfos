// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_write_region.h"

namespace ebpfos {
// A fixed, literal-zero memset writes object representation, including its
// padding and adjacent scalar fields. This names exactly that source span;
// it is not permission for an ordinary crossed-field scalar store. Every
// overlapped pointer must still be a complete slot. The verifier checks the
// actual stored value, nullability, ownership and modeled lifetime.
inline bool zeroFillWriteRegion(const BTF &image,unsigned id,uint64_t offset,
                                unsigned bytes,std::set<unsigned> &active) {
  id=image.strip(id);auto *type=image.type(id);
  int64_t size=type ? btf__resolve_size(image.data,id) : -1;
  if(!type || !bytes || bytes>8 || size<=0 || offset>=uint64_t(size) ||
      bytes>uint64_t(size)-offset)return false;
  if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))return true;
  if(btf_is_ptr(type))return !offset && bytes==btf__pointer_size(image.data);
  if(!active.insert(id).second)return false;
  bool result=false;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t width=btf__resolve_size(image.data,array->type);
    if(width>0 && offset/width<array->nelems &&
        uint64_t(array->nelems)*uint64_t(width)>=offset+bytes) {
      result=true;uint64_t at=offset;unsigned remaining=bytes;
      while(remaining && result) {
        unsigned part=std::min<uint64_t>(remaining,width-at%width);
        result=zeroFillWriteRegion(image,array->type,at%width,part,active);
        at+=part;remaining-=part;
      }
    }
  } else if(btf_is_union(type)) {
    // Keep pointer-bearing/empty/opaque unions conservative. A byte clear
    // must not select one alternative and overlook another pointer slot.
    std::set<unsigned> members;result=btf_vlen(type) && image.scalarStorage(id,members);
  } else if(btf_is_struct(type)) {
    result=true;uint64_t begin=offset,end=offset+bytes;
    for(unsigned i=0;i<btf_vlen(type) && result;++i) {
      auto member=btf_members(type)[i];uint64_t bits=btf_member_bit_offset(type,i);
      int64_t width=btf__resolve_size(image.data,member.type);
      if(width<0) {result=false;break;}
      if(!width)continue;
      unsigned bitfield=btf_member_bitfield_size(type,i);
      uint64_t start=bits/8,finish=(bits+(bitfield ? bitfield:uint64_t(width)*8)+7)/8;
      if(finish<=begin || start>=end)continue;
      // Masked bitfield writes have their own source proof. Do not broaden
      // this byte-clear rule across an ambiguous packed field description.
      if(bitfield || bits%8) {result=false;break;}
      uint64_t first=std::max(begin,start),last=std::min(end,finish);
      result=zeroFillWriteRegion(image,member.type,first-start,last-first,active);
    }
    // Uncovered bytes are padding inside this allocated record. The caller
    // already proved that the complete requested span is source-zeroed.
  }
  active.erase(id);return result;
}
} // namespace ebpfos
