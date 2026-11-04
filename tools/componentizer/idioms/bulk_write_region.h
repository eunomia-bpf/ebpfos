// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_write_region.h"
#include "union_representation_writes.h"

namespace ebpfos {
// A fixed source memory intrinsic writes object representation, including
// padding and adjacent scalar fields. This describes only its destination
// span, not a stored value or an ordinary crossed-field scalar store. Every
// overlapped pointer must be a complete slot. The verifier checks each actual
// stored value, nullability, ownership and modeled lifetime.
inline bool bulkWriteRegion(const BTF &image,unsigned id,uint64_t offset,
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
        result=bulkWriteRegion(image,array->type,at%width,part,active);
        at+=part;remaining-=part;
      }
    }
  } else if(btf_is_union(type)) {
    // The coverage predicate is value-independent: a copied representation
    // must cover whole pointer cells in every alternative, without choosing
    // an active arm or supplying a stored-value fact. Empty unions refuse.
    std::set<unsigned> members;result=btf_vlen(type) &&
        (image.scalarStorage(id,members) || completeZeroPointerWords(image,id,offset,bytes));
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
      result=bulkWriteRegion(image,member.type,first-start,last-first,active);
    }
    // Uncovered bytes are padding inside this allocated record. The caller
    // already proved that the complete requested span is source-written.
  }
  active.erase(id);return result;
}
// An optimized integer store may contain one complete scalar tail field and
// that record's trailing padding. Its exact IR store is the source footprint;
// it does not authorize an isolated padding write or crossing another field.
// Follow only uniquely containing source subobjects. Pointer/union/bitfield
// overlaps remain excluded, and the ordinary store checks still apply.
inline bool scalarTailWriteRegion(const BTF &image,unsigned id,uint64_t offset,
                                 unsigned bytes,std::set<unsigned> &active) {
  id=image.strip(id);auto *type=image.type(id);
  int64_t size=type ? btf__resolve_size(image.data,id) : -1;
  if(!type || !bytes || bytes>8 || size<=0 || offset>=uint64_t(size) ||
      bytes>uint64_t(size)-offset || !active.insert(id).second)return false;
  bool result=false;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t width=btf__resolve_size(image.data,array->type);
    if(width>0 && offset/width<array->nelems && bytes<=uint64_t(width)-offset%width)
      result=scalarTailWriteRegion(image,array->type,offset%width,bytes,active);
  } else if(btf_is_struct(type)) {
    unsigned overlapping=0;bool tail=false;
    uint64_t end=offset+bytes;
    for(unsigned i=0;i<btf_vlen(type);++i) {
      auto member=btf_members(type)[i];uint64_t bits=btf_member_bit_offset(type,i);
      int64_t width=btf__resolve_size(image.data,member.type);
      if(width<=0)continue;
      unsigned bitfield=btf_member_bitfield_size(type,i);
      uint64_t start=bits/8,finish=(bits+(bitfield ? bitfield:uint64_t(width)*8)+7)/8;
      if(finish<=offset || start>=end)continue;
      ++overlapping;
      if(bitfield || bits%8)continue;
      auto *field=image.type(image.strip(member.type));
      bool scalar=field && (btf_is_int(field) || btf_is_enum(field) || btf_is_enum64(field));
      if(scalar && start==offset && finish<end && end==uint64_t(size))tail=true;
      if(start<=offset && finish>=end)
        result=scalarTailWriteRegion(image,member.type,offset-start,bytes,active);
    }
    result=(result || tail) && overlapping==1;
  }
  active.erase(id);return result;
}
} // namespace ebpfos
