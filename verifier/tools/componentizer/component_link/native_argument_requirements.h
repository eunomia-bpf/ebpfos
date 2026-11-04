// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <cstring>
#include <string>

namespace ebpfos::component_link {
inline bool entryArgumentTag(const btf *types,unsigned function,int argument,
                             const char *name) {
 for(unsigned id=1;auto *tag=btf__type_by_id(types,id);++id)
  if(btf_is_decl_tag(tag) && tag->type==function &&
     btf_decl_tag(tag)->component_idx==argument &&
     !std::strcmp(btf__name_by_offset(types,tag->name_off),name))return true;
 return false;
}
inline bool entryArgumentNullable(const btf *types,unsigned function,
                                  const btf_param *parameters,unsigned argument) {
 const char *name=btf__name_by_offset(types,parameters[argument].name_off);
 auto length=std::strlen(name);
 return entryArgumentTag(types,function,argument,"arg:nullable") ||
        (length>=10 && !std::strcmp(name+length-10,"__nullable"));
}
// Mirror kernel/ebpfos/function_arguments.h's existing cold contract. A matching
// register layout cannot discharge an extra scalar bound,context or lifetime
// requirement. This is declaration matching,not another verifier analysis.
inline std::string entryArgumentRefusal(const btf *native,unsigned ni,
                                        const btf *compiled,unsigned ci) {
 auto *nf=btf__type_by_id(native,ni),*cf=btf__type_by_id(compiled,ci);
 if(!nf || !cf || !btf_is_func(nf) || !btf_is_func(cf))return "argument_requirements";
 auto *np=btf__type_by_id(native,nf->type),*cp=btf__type_by_id(compiled,cf->type);
 if(!np || !cp || !btf_is_func_proto(np) || !btf_is_func_proto(cp) ||
    btf_vlen(np)<btf_vlen(cp))return "argument_requirements";
 for(unsigned id=1;auto *tag=btf__type_by_id(compiled,id);++id) {
  if(!btf_is_decl_tag(tag) || tag->type!=ci)continue;
  int argument=btf_decl_tag(tag)->component_idx;
  const char *name=btf__name_by_offset(compiled,tag->name_off);
  if(argument<0 || std::strncmp(name,"arg:",4))continue;
  auto refusal="argument_requirement_"+std::to_string(argument);
  if(unsigned(argument)>=btf_vlen(cp))return refusal;
  if(!std::strcmp(name,"arg:ctx") || !std::strcmp(name,"arg:arena"))return refusal;
  if(!std::strcmp(name,"arg:nullable") || !std::strcmp(name,"arg:untrusted") ||
     !std::strcmp(name,"arg:readonly"))continue;
  if(!std::strcmp(name,"arg:trusted") || !std::strcmp(name,"arg:nonnull")) {
   if(!std::strcmp(name,"arg:trusted") &&
      entryArgumentTag(native,ni,argument,"arg:untrusted"))return refusal;
   if(entryArgumentNullable(native,ni,btf_params(np),argument) &&
      !entryArgumentTag(compiled,ci,argument,"arg:nullable"))return refusal;
   continue;
  }
  if(!entryArgumentTag(native,ni,argument,name))return refusal;
 }
 return {};
}
}
