// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <algorithm>
#include <functional>

namespace ebpfos {
struct WrittenObjectField {
  uint64_t offset,bytes,writtenOffset,writtenBytes;
  bool pointer;
};
// Describe every field overlapped by a fixed object-representation write.
// Partial fields are reported as partial, never silently dropped. Padding
// has no field value. Unions, bitfields and unknown extents stay unresolved.
// Array elements share a declaring-field invariant: the two boundary elements
// and one complete interior element represent every different overlap shape;
// equal shapes share one representative rather than expanding nested arrays.
inline bool writtenObjectFields(const BTF &image,unsigned root,uint64_t offset,
    uint64_t bytes,const std::function<void(WrittenObjectField)> &visit) {
  auto size=btf__resolve_size(image.data,root);
  if(size<=0 || offset>uint64_t(size) || bytes>uint64_t(size)-offset)return false;
  if(!bytes)return true;
  std::set<unsigned> active;
  std::vector<WrittenObjectField> fields;
  std::function<bool(unsigned,uint64_t,uint64_t,uint64_t)> walk;
  walk=[&](unsigned id,uint64_t base,uint64_t begin,uint64_t end) {
    id=image.strip(id);auto *type=image.type(id);
    int64_t width=type ? btf__resolve_size(image.data,id) : -1;
    if(!type || width<=0 || begin<base || end-base>uint64_t(width) || begin>=end)return false;
    if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type) || btf_is_ptr(type)) {
      fields.push_back({base,uint64_t(width),begin,end-begin,bool(btf_is_ptr(type))});return true;
    }
    if(!active.insert(id).second)return false;
    bool result=true;
    if(btf_is_array(type)) {
      auto *array=btf_array(type);int64_t stride=btf__resolve_size(image.data,array->type);
      if(stride<=0 || !array->nelems)result=false;
      else {
        auto first=(begin-base)/stride,last=(end-base-1)/stride;
        if(last>=array->nelems)result=false;
        else {
          std::set<uint64_t> indices{first,last};
          if(last>first+1)indices.insert(first+1);
          std::set<std::pair<uint64_t,uint64_t>> shapes;
          for(auto index:indices) {
            uint64_t at=base+index*stride;
            uint64_t start=std::max(begin,at),stop=std::min(end,at+stride);
            if(shapes.emplace(start-at,stop-at).second &&
                !walk(array->type,at,start,stop))result=false;
          }
        }
      }
    } else if(btf_is_struct(type)) {
      uint64_t previousEnd=base;
      for(unsigned i=0;i<btf_vlen(type);++i) {
        auto member=btf_members(type)[i];auto bits=btf_member_bit_offset(type,i);
        int64_t extent=btf__resolve_size(image.data,member.type);
        if(extent<0){result=false;break;}
        if(!extent)continue;
        uint64_t at=base+bits/8;
        if(at>base+uint64_t(width) || uint64_t(extent)>base+uint64_t(width)-at){result=false;break;}
        uint64_t finish=at+extent;
        // A malformed overlapping record is not a unique field partition.
        if(at<previousEnd || finish>base+uint64_t(width)){result=false;break;}
        previousEnd=finish;
        if(finish<=begin || at>=end)continue;
        if(bits%8 || btf_member_bitfield_size(type,i) ||
            !walk(member.type,at,std::max(begin,at),std::min(end,finish)))result=false;
      }
    } else result=false;
    active.erase(id);return result;
  };
  // Collect transactionally. A later ambiguous member cannot leave a prefix
  // that looks like a complete write description to the caller.
  if(!walk(root,0,offset,offset+bytes))return false;
  for(auto field:fields)visit(field);
  return true;
}
} // namespace ebpfos
