// SPDX-License-Identifier: GPL-2.0-only
// Append new substrate interfaces without renumbering retained native contracts.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

static std::vector<unsigned> references(const btf_type *t) {
 std::vector<unsigned> offsets;
 auto word=[&](const void *p){offsets.push_back((const char*)p-(const char*)t);};
 switch(btf_kind(t)) {
 case BTF_KIND_PTR:case BTF_KIND_TYPEDEF:case BTF_KIND_VOLATILE:
 case BTF_KIND_CONST:case BTF_KIND_RESTRICT:case BTF_KIND_FUNC:
 case BTF_KIND_TYPE_TAG:case BTF_KIND_VAR:case BTF_KIND_DECL_TAG:
  word(&t->type);break;
 case BTF_KIND_ARRAY:word(&btf_array(t)->type);word(&btf_array(t)->index_type);break;
 case BTF_KIND_STRUCT:case BTF_KIND_UNION:
  for(unsigned i=0;i<btf_vlen(t);++i)word(&btf_members(t)[i].type);break;
 case BTF_KIND_FUNC_PROTO:
  word(&t->type);for(unsigned i=0;i<btf_vlen(t);++i)word(&btf_params(t)[i].type);break;
 case BTF_KIND_DATASEC:
  for(unsigned i=0;i<btf_vlen(t);++i)word(&btf_var_secinfos(t)[i].type);break;
 case BTF_KIND_INT:case BTF_KIND_ENUM:case BTF_KIND_ENUM64:case BTF_KIND_FLOAT:case BTF_KIND_FWD:break;
 default:throw std::runtime_error("unsupported BTF kind");
 }
 return offsets;
}
int main(int argc,char **argv)try {
 if(argc<5)return 2;
 btf *target=btf__parse(argv[1],nullptr),*source=btf__parse(argv[2],nullptr);
 if(libbpf_get_error(target)||libbpf_get_error(source))return 3;
 unsigned before_count=btf__type_cnt(target),before_bytes=0;
 const void *raw=btf__raw_data(target,&before_bytes);
 std::vector<char> before((const char*)raw,(const char*)raw+before_bytes);
 std::map<unsigned,unsigned> ids;
 auto copy=[&](auto &self,unsigned id)->unsigned {
  if(!id)return 0;if(ids.count(id))return ids.at(id);
  const btf_type *t=btf__type_by_id(source,id);if(!t)throw std::runtime_error("missing source type");
  auto offsets=references(t);int next=btf__add_type(target,source,t);
  if(next<0)throw std::runtime_error("cannot append type");ids[id]=next;
  for(unsigned offset:offsets){
   unsigned original;std::memcpy(&original,(const char*)t+offset,sizeof(original));
   unsigned mapped=self(self,original);
   // Appending children may reallocate target's type buffer.
   char *destination=(char*)btf__type_by_id(target,next);
   std::memcpy(destination+offset,&mapped,sizeof(mapped));
  }
  return next;
 };
 std::vector<unsigned> functions;
 for(int i=4;i<argc;++i){
  if(btf__find_by_name_kind(target,argv[i],BTF_KIND_FUNC)>0)throw std::runtime_error("existing interface collision");
  unsigned found=0;
  for(unsigned id=1;id<btf__type_cnt(source);++id){
   const auto *t=btf__type_by_id(source,id);
   if(btf_is_func(t)&&!strcmp(argv[i],btf__name_by_offset(source,t->name_off))){if(found)throw std::runtime_error("ambiguous source function");found=id;}
  }
  if(!found)throw std::runtime_error("missing source function");
  copy(copy,found);functions.push_back(found);
 }
 // Preserve actual argument/function annotations as well as their prototypes.
 for(unsigned id=1;id<btf__type_cnt(source);++id){
  const auto *t=btf__type_by_id(source,id);
  if(!btf_is_decl_tag(t))continue;
  if(ids.count(t->type))copy(copy,id);
 }
 unsigned bytes=0;raw=btf__raw_data(target,&bytes);
 const auto *a=(const btf_header*)before.data(),*b=(const btf_header*)raw;
 const char *old_base=before.data()+a->hdr_len,*new_base=(const char*)raw+b->hdr_len;
 if(memcmp(old_base+a->type_off,new_base+b->type_off,a->type_len)||
    memcmp(old_base+a->str_off,new_base+b->str_off,a->str_len))throw std::runtime_error("retained contracts changed");
 std::ofstream out(argv[3],std::ios::binary);out.write((const char*)raw,bytes);if(!out)return 4;
 std::cout<<"{\"retained_types\":"<<before_count-1<<",\"appended_types\":"<<btf__type_cnt(target)-before_count<<",\"functions\":"<<functions.size()<<",\"old_contract_bytes_equal\":true}\n";
 btf__free(source);btf__free(target);return 0;
}catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
