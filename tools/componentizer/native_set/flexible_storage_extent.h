// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <cstdint>
#include <unordered_set>
#include <vector>

namespace ebpfos::native_set {
// A static flexible-array initializer enlarges the allocation, not its C
// record type. Keep that distinction in DATASEC and never resize the record.
// Elements must have a complete, fixed stride. Pointer pointees do not affect
// that stride; by-value records and arrays must themselves be complete.
inline bool fixedStorageElement(const btf *image,unsigned id) {
  std::vector<unsigned> pending{id};std::unordered_set<unsigned> seen;
  while(!pending.empty()) {
    unsigned next=pending.back();pending.pop_back();
    int resolved=btf__resolve_type(image,next);
    if(resolved<=0 || btf__resolve_size(image,next)<=0)return false;
    if(!seen.insert(resolved).second)continue;
    auto *type=btf__type_by_id(image,resolved);
    if(btf_is_ptr(type) || btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))continue;
    if(btf_is_array(type)) {
      if(!btf_array(type)->nelems)return false;
      pending.push_back(btf_array(type)->type);
    } else if(btf_is_struct(type) || btf_is_union(type)) {
      for(unsigned i=0;i<btf_vlen(type);++i)pending.push_back(btf_members(type)[i].type);
    } else return false;
  }
  return true;
}
inline unsigned flexibleStorageElement(const btf *image,unsigned id,uint64_t bytes) {
  int resolved=btf__resolve_type(image,id);
  auto *record=resolved>0 ? btf__type_by_id(image,resolved) : nullptr;
  if(!record || !btf_is_struct(record) || !btf_vlen(record) ||
      !record->size || bytes<=record->size)return 0;
  unsigned last=btf_vlen(record)-1;
  if(btf_member_bitfield_size(record,last) ||
      btf_member_bit_offset(record,last)!=uint64_t(record->size)*8)return 0;
  resolved=btf__resolve_type(image,btf_members(record)[last].type);
  auto *array=resolved>0 ? btf__type_by_id(image,resolved) : nullptr;
  if(!array || !btf_is_array(array) || btf_array(array)->nelems)return 0;
  unsigned element=btf_array(array)->type;
  int64_t width=btf__resolve_size(image,element);
  if(!fixedStorageElement(image,element) || width<=0 ||
      (bytes-record->size)%uint64_t(width))return 0;
  return element;
}
inline bool allocatedStorageExtent(const btf *image,unsigned id,uint64_t bytes) {
  auto size=btf__resolve_size(image,id);
  return size>0 && (uint64_t(size)==bytes || flexibleStorageElement(image,id,bytes));
}
template<class Image>
auto flexibleStorageElement(const Image &image,unsigned id,uint64_t bytes)
    -> decltype(image.data,unsigned()) {
  return flexibleStorageElement(image.data,id,bytes);
}
template<class Image>
auto allocatedStorageExtent(const Image &image,unsigned id,uint64_t bytes)
    -> decltype(image.data,bool()) {
  return allocatedStorageExtent(image.data,id,bytes);
}
} // namespace ebpfos::native_set
