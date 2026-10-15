// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <cstdint>

namespace ebpfos::native_set {
// A static flexible-array initializer enlarges the allocation, not its C
// record type. Keep that distinction in DATASEC and never resize the record.
// Only a complete scalar-element tail at the nominal end is represented here.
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
  resolved=btf__resolve_type(image,element);
  auto *scalar=resolved>0 ? btf__type_by_id(image,resolved) : nullptr;
  int64_t width=btf__resolve_size(image,element);
  if(!scalar || (!btf_is_int(scalar) && !btf_is_enum(scalar) && !btf_is_enum64(scalar)) ||
      width<=0 || (bytes-record->size)%uint64_t(width))return 0;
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
