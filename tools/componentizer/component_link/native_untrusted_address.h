// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <cstring>
namespace ebpfos::component_link {
inline const btf_type *entryAddressType(const btf *types,unsigned id) {
 for(unsigned depth=0;depth<32;++depth) {
  auto *t=btf__type_by_id(types,id);if(!t)return nullptr;
  if(!btf_is_typedef(t)&&!btf_is_const(t)&&!btf_is_volatile(t)&&!btf_is_restrict(t))return t;
  id=t->type;
 }return nullptr;
}
// This input is an address,not readable/writable object storage. Normal global
// verification retains untrusted probe-only access and zero memory extent.
inline bool entryUntrustedAddressInput(const btf *native,unsigned input,
 const btf *compiled,unsigned actual,unsigned function,unsigned argument) {
 auto *n=entryAddressType(native,input),*c=entryAddressType(compiled,actual);
 if(!n||!c||!btf_is_ptr(n)||!btf_is_ptr(c)||c->type)return false;
 unsigned id=n->type,depth=0;
 for(;id&&depth<32;++depth) {
  auto *t=btf__type_by_id(native,id);if(!t||btf_is_type_tag(t))return false;
  if(!btf_is_typedef(t)&&!btf_is_const(t)&&!btf_is_volatile(t)&&!btf_is_restrict(t))break;
  id=t->type;
 }if(depth==32)return false;
 bool untrusted=false;
 for(unsigned id=1;auto *t=btf__type_by_id(compiled,id);++id) {
  if(!btf_is_decl_tag(t)||t->type!=function||btf_decl_tag(t)->component_idx!=int(argument))continue;
  auto *name=btf__name_by_offset(compiled,t->name_off);
  if(std::strncmp(name,"arg:",4))continue;
  if(!std::strcmp(name,"arg:untrusted"))untrusted=true;
  else if(std::strcmp(name,"arg:nonnull"))return false;
 }return untrusted;
}
}
