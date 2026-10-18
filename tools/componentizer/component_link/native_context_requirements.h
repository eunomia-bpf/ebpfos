// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <cstring>

namespace ebpfos::component_link {
// Cold interface compatibility only. The load verifier does not prove the
// implementation of source context transfers. Matching declarations therefore
// cannot authorize a replacement that promises one; reject unsupported effects.
inline bool entryContextPrecondition(const char *name) {
 return !std::strncmp(name,"context_require:",sizeof("context_require:")-1) ||
        !std::strncmp(name,"context_require_shared:",sizeof("context_require_shared:")-1) ||
        !std::strncmp(name,"context_exclude:",sizeof("context_exclude:")-1);
}
inline bool entryContextDirection(const btf *from,unsigned function,
                                  const btf *to,unsigned other,bool nativeRequirements) {
 for(unsigned i=1;auto *tag=btf__type_by_id(from,i);++i) {
  if(!btf_is_decl_tag(tag) || tag->type!=function)continue;
  auto *name=btf__name_by_offset(from,tag->name_off);
  if(std::strncmp(name,"context_",8))continue;
  if(btf_decl_tag(tag)->component_idx!=-1)return false;
  if(!entryContextPrecondition(name))return false;
  if(nativeRequirements && entryContextPrecondition(name))continue;
  bool matched=false;
  for(unsigned j=1;auto *candidate=btf__type_by_id(to,j);++j)
   if(btf_is_decl_tag(candidate) && candidate->type==other &&
      btf_decl_tag(candidate)->component_idx==-1 &&
      !std::strcmp(name,btf__name_by_offset(to,candidate->name_off))) {
    matched=true;break;
   }
  if(!matched)return false;
 }
 return true;
}
inline bool entryContextRequirements(const btf *native,unsigned ni,
                                     const btf *compiled,unsigned ci) {
 return entryContextDirection(native,ni,compiled,ci,true) &&
        entryContextDirection(compiled,ci,native,ni,false);
}
}
