// SPDX-License-Identifier: GPL-2.0-only
// Evaluation source headers from the exact native image, using libbpf's C API.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdarg>
#include <cstdio>
static void print(void *file,const char *format,va_list args) {
 vfprintf(static_cast<FILE*>(file),format,args);
}
int main(int argc,char **argv) {
 if(argc<4)return 2;
 auto *types=btf__parse(argv[1],nullptr);if(libbpf_get_error(types))return 3;
 FILE *file=fopen(argv[2],"w");if(!file)return 4;
 auto *dump=btf_dump__new(types,print,file,nullptr);if(libbpf_get_error(dump))return 5;
 puts("type,bytes");
 for(int i=3;i<argc;++i){int id=btf__find_by_name_kind(types,argv[i],BTF_KIND_STRUCT);
  if(id<=0||btf_dump__dump_type(dump,id))return 6;
  printf("%s,%lld\n",argv[i],(long long)btf__resolve_size(types,id));}
 btf_dump__free(dump);btf__free(types);return fclose(file)?7:0;
}
