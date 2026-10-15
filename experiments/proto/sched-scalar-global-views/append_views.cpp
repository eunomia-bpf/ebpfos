// SPDX-License-Identifier: GPL-2.0-only
// Append read-only BPF scalar address descriptions; preserve all existing IDs.
#include "views.h"
#include <cstdio>
#include <cstdlib>
int main(int argc,char **argv){
 if(argc!=3)return 2;const char *path=std::getenv("PX2_SCALAR_VIEWS");if(!path)return 3;auto views=read_views(path);if(views.size()!=2)return 4;auto *b=btf__parse(argv[1],nullptr);if(libbpf_get_error(b))return 5;
 unsigned old=btf__type_cnt(b);for(auto &v:views){if(!valid_view(b,v)||btf__find_by_name_kind(b,v.alias.c_str(),BTF_KIND_VAR)>=0)return 6;if(btf__add_var(b,v.alias.c_str(),BTF_VAR_GLOBAL_ALLOCATED,v.type)<0)return 7;}
 if(btf__type_cnt(b)!=old+2)return 8;unsigned size;auto *bytes=btf__raw_data(b,&size);FILE *file=fopen(argv[2],"wb");if(!file)return 9;bool ok=bytes&&fwrite(bytes,1,size,file)==size;ok=fclose(file)==0&&ok;btf__free(b);return ok?0:10;
}
