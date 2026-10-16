// SPDX-License-Identifier: GPL-2.0-only
// Read the callable contract actually emitted to the object, not source intent.
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <cstdio>
#include <string>
int main(int argc,char **argv){
 if(argc!=3)return 2;auto *object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 3;auto *types=bpf_object__btf(object);if(!types)return 4;
 std::string name=argv[2],encoded="__wk_btf_";const char hex[]="0123456789abcdef";for(unsigned char c:name){encoded+=hex[c>>4];encoded+=hex[c&15];}
 int id=btf__find_by_name_kind(types,name.c_str(),BTF_KIND_FUNC);if(id<0)id=btf__find_by_name_kind(types,encoded.c_str(),BTF_KIND_FUNC);if(id<0)return 5;
 auto *function=btf__type_by_id(types,id);auto *prototype=btf__type_by_id(types,function->type);if(!prototype||!btf_is_func_proto(prototype))return 6;
 puts("function,argument,linkage,pointee_kind,pointee_name,tags");
 for(unsigned n=0;n<btf_vlen(prototype);++n){
  unsigned type=btf__resolve_type(types,btf_params(prototype)[n].type);auto *t=btf__type_by_id(types,type);unsigned target=t&&btf_is_ptr(t)?btf__resolve_type(types,t->type):0;auto *pointee=btf__type_by_id(types,target);std::string tags;
  for(unsigned k=1;k<btf__type_cnt(types);++k){auto *tag=btf__type_by_id(types,k);if(btf_is_decl_tag(tag)&&tag->type==unsigned(id)&&btf_decl_tag(tag)->component_idx==int(n)){if(!tags.empty())tags+=';';tags+=btf__name_by_offset(types,tag->name_off);}}
  printf("%s,%u,%u,%u,%s,%s\n",argv[2],n,btf_vlen(function),pointee?btf_kind(pointee):0,pointee?btf__name_by_offset(types,pointee->name_off):"",tags.c_str());
 }
 bpf_object__close(object);return 0;
}
