// SPDX-License-Identifier: GPL-2.0-only
// Read actual ELF BTF linkage for statistics-only successful load attribution.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
int main(int argc,char **argv){
 if(argc!=2)return 2;auto *types=btf__parse(argv[1],nullptr);if(libbpf_get_error(types))return 3;
 puts("function,type_id,linkage");
 for(unsigned i=1;i<btf__type_cnt(types);++i){auto *t=btf__type_by_id(types,i);if(t&&BTF_INFO_KIND(t->info)==BTF_KIND_FUNC)printf("%s,%u,%u\n",btf__name_by_offset(types,t->name_off),i,BTF_INFO_VLEN(t->info));}
 btf__free(types);return 0;
}
