// SPDX-License-Identifier: GPL-2.0-only
// Check the property needed when reusing compiled descriptor/type IDs: every
// original type stays at its ID. Only allocated VAR storage descriptions may
// gain the existing zero-offset wrapper; callable contracts remain byte equal.
#include "global_storage_views.h"
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 btf *old=btf__parse(argv[1],nullptr),*next=btf__parse(argv[2],nullptr);
 if(libbpf_get_error(old)||libbpf_get_error(next))return 3;
 unsigned total=btf__type_cnt(old),functions=0,views=0,bytes=0;
 if(btf__type_cnt(next)<total)return 4;
 const void *raw=btf__raw_data(old,&bytes);auto *header=(const btf_header *)raw;
 for(unsigned id=1;id<total;++id) {
  const auto *a=btf__type_by_id(old,id),*b=btf__type_by_id(next,id);
  const auto *end=id+1<total ? (const char *)btf__type_by_id(old,id+1) :
      (const char *)raw+header->hdr_len+header->type_off+header->type_len;
  size_t size=end-(const char *)a;
  if(btf_is_var(a)&&a->type!=b->type) {
   if(a->name_off!=b->name_off||a->info!=b->info||
      btf_var(a)->linkage!=btf_var(b)->linkage||
      ebpfos::native_set::globalStorageValue(next,b->type)!=a->type) {
    std::fprintf(stderr,"storage mismatch at ID %u\n",id);return 5;
   }
   ++views;
  } else if(std::memcmp(a,b,size)) {
   std::fprintf(stderr,"type changed at ID %u (%s), kind %u\n",id,
       btf__name_by_offset(old,a->name_off),btf_kind(a));
   for(size_t i=0;i<size;++i)std::fprintf(stderr,"%02x/%02x ",((const unsigned char*)a)[i],((const unsigned char*)b)[i]);
   std::fprintf(stderr,"\n");return 6;
  }
  functions+=btf_is_func(a);
 }
 std::printf("original_types,functions,changed_var_views,appended_types\n%u,%u,%u,%u\n",
     total-1,functions,views,btf__type_cnt(next)-total);
 btf__free(old);btf__free(next);return 0;
}
