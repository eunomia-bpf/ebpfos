// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <functional>
#include <map>
#include <set>
#include <string>
namespace ebpfos {
// Read-only census support: import exactly the reachable prototype graphs into
// a private BTF instance, including reverse DECL_TAG edges. Preserve all source
// layouts and tags; no original FUNC, VAR, or source numeric ID is imported.
// The resulting TYPEDEF witnesses are metadata, never executable FUNC records.
inline int importSourcePrototypes(btf *image,const btf *source,
    const std::map<std::string,unsigned> &roots) {
  std::set<unsigned> needed;
  bool valid=true;
  std::function<void(unsigned)> visit=[&](unsigned id) {
    if(!id || !valid || !needed.insert(id).second)return;
    auto *t=btf__type_by_id(source,id);if(!t){valid=false;return;}
    switch(btf_kind(t)) {
    case BTF_KIND_PTR:case BTF_KIND_TYPEDEF:case BTF_KIND_CONST:case BTF_KIND_VOLATILE:
    case BTF_KIND_RESTRICT:case BTF_KIND_TYPE_TAG:case BTF_KIND_DECL_TAG:visit(t->type);break;
    case BTF_KIND_FUNC_PROTO:
      visit(t->type);for(unsigned i=0;i<btf_vlen(t);++i)visit(btf_params(t)[i].type);break;
    case BTF_KIND_STRUCT:case BTF_KIND_UNION:
      for(unsigned i=0;i<btf_vlen(t);++i)visit(btf_members(t)[i].type);break;
    case BTF_KIND_ARRAY:visit(btf_array(t)->type);visit(btf_array(t)->index_type);break;
    case BTF_KIND_INT:case BTF_KIND_ENUM:case BTF_KIND_ENUM64:case BTF_KIND_FLOAT:case BTF_KIND_FWD:break;
    default:valid=false;
    }
  };
  for(auto &[name,id]:roots) {
    auto *t=btf__type_by_id(source,id);
    if(!t || !btf_is_func_proto(t))return -1;
    visit(id);
  }
  bool changed=true;
  while(changed && valid) {
    changed=false;
    for(unsigned i=1;i<btf__type_cnt(source);++i) {
      auto *t=btf__type_by_id(source,i);
      if(btf_is_decl_tag(t) && needed.count(t->type) && !needed.count(i)) {visit(i);changed=true;}
    }
  }
  if(!valid)return -1;
  std::map<unsigned,unsigned> remap{{0,0}};
  for(unsigned id:needed) {
    int added=btf__add_type(image,source,btf__type_by_id(source,id));if(added<0)return added;
    remap[id]=added;
  }
  auto fix=[&](unsigned &id) {auto i=remap.find(id);if(i==remap.end())return false;id=i->second;return true;};
  for(unsigned id:needed) {
    auto *t=const_cast<btf_type *>(btf__type_by_id(image,remap.at(id)));
    unsigned kind=btf_kind(t);
    if(kind==BTF_KIND_PTR || kind==BTF_KIND_TYPEDEF || kind==BTF_KIND_CONST || kind==BTF_KIND_VOLATILE ||
       kind==BTF_KIND_RESTRICT || kind==BTF_KIND_TYPE_TAG || kind==BTF_KIND_DECL_TAG || kind==BTF_KIND_FUNC_PROTO)
      if(!fix(t->type))return -1;
    if(btf_is_struct(t) || btf_is_union(t))for(unsigned i=0;i<btf_vlen(t);++i)
      if(!fix(const_cast<btf_member *>(btf_members(t))[i].type))return -1;
    if(btf_is_func_proto(t))for(unsigned i=0;i<btf_vlen(t);++i)
      if(!fix(const_cast<btf_param *>(btf_params(t))[i].type))return -1;
    if(btf_is_array(t)) {
      auto *array=const_cast<struct btf_array *>(btf_array(t));if(!fix(array->type) || !fix(array->index_type))return -1;
    }
  }
  for(auto &[symbol,prototype]:roots) {
    auto name=std::string("__ebpfos_source_reference_type_")+symbol;
    for(unsigned i=1;i<btf__type_cnt(image);++i) {
      auto *t=btf__type_by_id(image,i);
      if(btf_is_typedef(t) && name==btf__name_by_offset(image,t->name_off))return -1;
    }
    if(btf__add_typedef(image,name.c_str(),remap.at(prototype))<0)return -1;
  }
  return roots.size();
}
} // namespace ebpfos
