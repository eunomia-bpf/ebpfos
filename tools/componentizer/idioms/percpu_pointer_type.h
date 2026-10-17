// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"

namespace ebpfos::native_set {
// The immediate pointee must name a CPU template. A deeper pointer's tag
// cannot qualify this pointer. This describes a checked type obligation;
// it grants no non-NULL, bounds, instance or lifetime fact for the value.
inline bool kernelCpuPointer(const ebpfos::BTF &image,unsigned id) {
  auto *pointer=image.type(image.strip(id));
  if(!pointer || !btf_is_ptr(pointer))return false;
  id=pointer->type;
  for(unsigned count=0;id && count<btf__type_cnt(image.data);++count) {
    auto *type=image.type(id);if(!type)return false;
    if(btf_is_type_tag(type)) {
      if(image.name(id)=="percpu")return true;
    } else if(!btf_is_typedef(type) && !btf_is_const(type) &&
        !btf_is_volatile(type) && !btf_is_restrict(type))return false;
    id=type->type;
  }
  return false;
}
} // namespace ebpfos::native_set
