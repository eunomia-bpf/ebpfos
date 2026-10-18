// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
namespace ebpfos::component_link {
// A native suffix supplies no values or capabilities to a shorter compiled
// prefix. Keep this form within ordinary scalar/pointer C register classes.
inline bool entryNativeRegisterInputs(const btf *native,const btf_type *prototype) {
  for(unsigned i=0;i<btf_vlen(prototype);++i) {
    auto *type=btf__type_by_id(native,btf_params(prototype)[i].type);
    for(unsigned depth=0;type && depth<32;++depth) {
      if(!(btf_is_typedef(type)||btf_is_const(type)||btf_is_volatile(type)||btf_is_restrict(type)))break;
      type=btf__type_by_id(native,type->type);
    }
    if(!type || !(btf_is_ptr(type) || ((btf_is_int(type)||btf_is_enum(type)||btf_is_enum64(type)) && type->size && type->size<=8)))return false;
  }
  return true;
}
inline bool entryNativePrefix(const btf *native,const btf_type *n,const btf_type *c) {
  return btf_vlen(c)<btf_vlen(n) && btf_vlen(c)<=5 && entryNativeRegisterInputs(native,n);
}
}
