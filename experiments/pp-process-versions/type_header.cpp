// SPDX-License-Identifier: GPL-2.0-only
// Emit complete native record declarations through libbpf's BTF dumper.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdarg>
#include <cstdio>
static void print(void *,const char *format,va_list args){vprintf(format,args);}
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 btf *types=btf__parse(argv[1],nullptr);if(libbpf_get_error(types))return 3;
 int id=btf__find_by_name_kind(types,argv[2],BTF_KIND_STRUCT);if(id<0)return 4;
 btf_dump *dump=btf_dump__new(types,print,nullptr,nullptr);
 if(libbpf_get_error(dump))return 5;
 int error=btf_dump__dump_type(dump,id);
 btf_dump__free(dump);btf__free(types);return error?6:0;
}
