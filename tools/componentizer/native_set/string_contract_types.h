// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
namespace ebpfos::native_set {
inline bool kernelStringParameter(const BTF &image,unsigned id) {
  auto unqualified=[&](unsigned next) {
    std::set<unsigned> seen;
    while(next && seen.insert(next).second) {
      auto *t=image.type(next);if(!t)return 0u;
      if(btf_is_typedef(t) || btf_is_const(t) || btf_is_volatile(t) || btf_is_restrict(t))next=t->type;
      else return next;
    }
    return 0u;
  };
  auto *pointer=image.type(unqualified(id));
  unsigned leaf=pointer && btf_is_ptr(pointer)?unqualified(pointer->type):0;
  auto *character=image.type(leaf);
  // __str has a readonly-map contract. It cannot replace a user/per-CPU/RCU
  // pointer's different address and lifetime contract by stripping TYPE_TAGs.
  return character && btf_is_int(character) && character->size==1 &&
      btf_int_bits(character)==8 && !btf_int_offset(character) && image.name(leaf)=="char";
}
}
