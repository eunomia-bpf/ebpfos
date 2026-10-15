// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"

namespace ebpfos::native_set {
// A static flexible-array initializer enlarges the allocation, not its C
// record type. Keep that distinction in DATASEC and never resize the record.
// Only a complete scalar-element tail at the nominal end is represented here.
inline unsigned flexibleStorageElement(const BTF &image,unsigned id,uint64_t bytes) {
  auto *record=image.type(image.strip(id));
  if(!record || !btf_is_struct(record) || !btf_vlen(record) ||
      !record->size || bytes<=record->size)return 0;
  unsigned last=btf_vlen(record)-1;
  if(btf_member_bitfield_size(record,last) ||
      btf_member_bit_offset(record,last)!=uint64_t(record->size)*8)return 0;
  auto *array=image.type(image.strip(btf_members(record)[last].type));
  if(!array || !btf_is_array(array) || btf_array(array)->nelems)return 0;
  unsigned element=btf_array(array)->type;
  auto *scalar=image.type(image.strip(element));
  int64_t width=btf__resolve_size(image.data,element);
  if(!scalar || (!btf_is_int(scalar) && !btf_is_enum(scalar) && !btf_is_enum64(scalar)) ||
      width<=0 || (bytes-record->size)%uint64_t(width))return 0;
  return element;
}
inline bool allocatedStorageExtent(const BTF &image,unsigned id,uint64_t bytes) {
  auto size=btf__resolve_size(image.data,id);
  return size>0 && (uint64_t(size)==bytes || flexibleStorageElement(image,id,bytes));
}
} // namespace ebpfos::native_set
