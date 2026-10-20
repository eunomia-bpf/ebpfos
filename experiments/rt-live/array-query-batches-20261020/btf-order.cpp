// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
static void print(void*,const char *format,va_list args) { vprintf(format,args); }
int main(int argc,char **argv) {
 if(argc!=2&&argc!=3)return 1;
 struct btf *b=btf__parse(argv[1],NULL);if(libbpf_get_error(b))return 2;
 if(argc==3) {
  if(!strcmp(argv[2],"--definition")) {
   int id=btf__find_by_name_kind(b,"btf",BTF_KIND_STRUCT);if(id<=0)return 3;
   auto*d=btf_dump__new(b,print,nullptr,nullptr);if(libbpf_get_error(d))return 6;
   int rc=btf_dump__dump_type(d,id);btf_dump__free(d);btf__free(b);return rc!=0;
  }
  return 7;
 }
 unsigned bad=0,n=btf__type_cnt(b);const char *last="";
 puts("check,index,previous,current");
 for(unsigned i=1;i<n;i++){
  const struct btf_type*t=btf__type_by_id(b,i);const char*name=btf__name_by_offset(b,t->name_off);
  if(strcmp(last,name)>0){if(bad<8)printf("descending,%u,%s,%s\n",i,last,name);bad++;}last=name;
 }
 printf("total_types,%u,,\n",n);printf("descending_name_pairs,%u,,\n",bad);btf__free(b);return 0;
}
