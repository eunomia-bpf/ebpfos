// SPDX-License-Identifier: GPL-2.0-only
// Add allocation descriptions without renumbering an already linked image's
// function/type IDs. The native machine object and all FUNC graphs stay intact.
#include "global_storage_views.h"
#include <bpf/libbpf.h>
#include <cstdio>
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 btf *types=btf__parse(argv[1],nullptr);
 if(libbpf_get_error(types))return 3;
 int views=ebpfos::native_set::describeGlobalStorageViews(types);
 if(views<0){btf__free(types);return 4;}
 unsigned size;const void *bytes=btf__raw_data(types,&size);
 FILE *out=fopen(argv[2],"wb");
 if(!out){btf__free(types);return 5;}
 bool ok=bytes&&fwrite(bytes,1,size,out)==size;
 ok=fclose(out)==0&&ok;
 std::printf("prepared %d storage descriptions; existing type IDs preserved\n",views);
 btf__free(types);return ok?0:6;
}
