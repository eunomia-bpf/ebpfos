// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdarg>
#include <cstdio>
#include <initializer_list>
static void emit(void*,const char *format,va_list args){vprintf(format,args);}
int main(int argc,char **argv)
{
 if(argc!=2)return 1;
 auto*b=btf__parse(argv[1],nullptr);if(libbpf_get_error(b))return 2;
 auto*d=btf_dump__new(b,emit,nullptr,nullptr);if(libbpf_get_error(d))return 3;
 for(const char*name:{"task_struct","vm_area_struct"}){
  int id=btf__find_by_name_kind(b,name,BTF_KIND_STRUCT);if(id<1||btf_dump__dump_type(d,id))return 4;
 }
 int id=btf__find_by_name_kind(b,"bpf_map_type",BTF_KIND_ENUM);if(id<1||btf_dump__dump_type(d,id))return 5;
 btf_dump__free(d);btf__free(b);return 0;
}
