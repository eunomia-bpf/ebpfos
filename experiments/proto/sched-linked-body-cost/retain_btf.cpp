// SPDX-License-Identifier: GPL-2.0-only
// An added diagnostic caller needs no change to existing native BTF contracts.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
int main(int argc,char **argv){
 if(argc!=3)return 2;auto *types=btf__parse(argv[1],nullptr);
 if(libbpf_get_error(types))return 3;
 unsigned size;auto *bytes=btf__raw_data(types,&size);auto *file=fopen(argv[2],"wb");
 if(!file){btf__free(types);return 4;}
 bool ok=bytes&&fwrite(bytes,1,size,file)==size;ok=fclose(file)==0&&ok;
 btf__free(types);return ok?0:5;
}
