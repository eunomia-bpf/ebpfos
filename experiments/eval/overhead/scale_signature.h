// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scale_observe.h"
#include "../../../tools/componentizer/component_link/native_scalar_record_abi.h"
#include <algorithm>
#include <cstring>
#include <string>

static inline bool syscall_arguments(const btf *types, const std::string &name, scale_config &cfg) {
 int id=btf__find_by_name_kind(types,name.c_str(),BTF_KIND_FUNC); if(id<=0) return false;
 const btf_type *func=btf__type_by_id(types,id), *proto=btf__type_by_id(types,func->type);
 if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=1) return false;
 int pointer=btf__resolve_type(types,btf_params(proto)[0].type);
 const btf_type *ptr=pointer>0?btf__type_by_id(types,pointer):nullptr;
 if(!ptr || !btf_is_ptr(ptr)) return false;
 int pointee=btf__resolve_type(types,ptr->type);
 const btf_type *frame=pointee>0?btf__type_by_id(types,pointee):nullptr;
 if(!frame || !btf_is_struct(frame) || strcmp(btf__name_by_offset(types,frame->name_off),"pt_regs")) return false;
 // These are the x86-64 syscall ABI's first five words. Resolve their actual
 // image offsets instead of assuming a kernel structure layout. This suite's
 // selected calls use at most four semantic arguments; the sixth is unpriced.
 const char *fields[]={"di","si","dx","r10","r8"};
 for(unsigned i=0;i<5;++i) {
  bool found=false; const btf_member *members=btf_members(frame);
  for(unsigned j=0;j<btf_vlen(frame);++j) if(!strcmp(fields[i],btf__name_by_offset(types,members[j].name_off))) {
   unsigned bits=btf_member_bit_offset(frame,j);
   if(bits%8 || btf_member_bitfield_size(frame,j) || btf__resolve_size(types,members[j].type)!=8) return false;
   cfg.frame_offsets[i]=bits/8; cfg.masks[i]=~0ULL; found=true; break;
  }
  if(!found) return false;
 }
 cfg.frame_arguments=1; cfg.argc=5; cfg.pointers=0; return true;
}

// Observe the actual native argument registers. The existing ABI classifier
// admits only complete scalar words in INTEGER records; it does not add an
// entry adapter, rewrite code or grant a pointer capability.
static inline scale_config signature(const btf *types, const std::string &name, const btf *compiled = nullptr) {
 scale_config cfg{}; cfg.period = 8;
 int id = btf__find_by_name_kind(types, name.c_str(), BTF_KIND_FUNC);
 if (id <= 0) return cfg;
 auto *func = btf__type_by_id(types, id); auto *proto = btf__type_by_id(types, func->type);
 cfg.argc = std::min(5u, unsigned(btf_vlen(proto)));
 auto *params = btf_params(proto);
 int physical_id = compiled ? btf__find_by_name_kind(compiled, name.c_str(), BTF_KIND_FUNC) : 0;
 auto *physical_func = physical_id > 0 ? btf__type_by_id(compiled, physical_id) : nullptr;
 auto *physical = physical_func ? btf__type_by_id(compiled, physical_func->type) : nullptr;
 std::vector<ebpfos::component_link::ScalarRecordWord> record_words;
 bool records = physical_func && ebpfos::component_link::scalarRecordInputs(
     types, id, compiled, physical_id) &&
     ebpfos::component_link::scalarRecordWords(types, id, record_words);
 if (records) cfg.argc = record_words.size();
 for (unsigned i = 0; i < cfg.argc; ++i) {
  if (records) { cfg.masks[i] = ~0ULL; continue; }
  int resolved = btf__resolve_type(types, params[i].type);
  auto *type = resolved > 0 ? btf__type_by_id(types, resolved) : nullptr;
  if (type && btf_is_ptr(type)) cfg.pointers |= 1u << i;
  // A compiler address word consumes all pointer bits, without dereferencing
  // them. Match those bits in both arms using its existing physical BTF type.
  if (physical && btf_is_func_proto(physical) && i < btf_vlen(physical)) {
   int id = btf__resolve_type(compiled, btf_params(physical)[i].type);
   auto *word = id > 0 ? btf__type_by_id(compiled, id) : nullptr;
   if (word && btf_is_int(word) && word->size == 8 &&
       !strcmp(btf__name_by_offset(compiled, word->name_off), "__ebpfos_address_bits"))
    cfg.pointers &= ~(1u << i);
  }
  long size = btf__resolve_size(types, params[i].type);
  cfg.masks[i] = size > 0 && size < 8 ? (1ULL << (size * 8)) - 1 : ~0ULL;
 }
 int result = btf__resolve_type(types, proto->type);
 if (result > 0) cfg.result_pointer = btf_is_ptr(btf__type_by_id(types, result));
 long result_size = proto->type ? btf__resolve_size(types, proto->type) : 0;
 cfg.result_mask = !proto->type ? 0 : result_size > 0 && result_size < 8 ? (1ULL << (result_size * 8)) - 1 : ~0ULL;
 auto frame = cfg;
 if (syscall_arguments(types, name, frame)) cfg = frame;
 return cfg;
}
