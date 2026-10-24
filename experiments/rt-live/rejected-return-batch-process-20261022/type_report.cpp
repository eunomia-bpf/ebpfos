// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
int main(int argc,char **argv)
{
 if(argc!=4)return 2;
 btf *types=btf__parse(argv[1],nullptr);if(libbpf_get_error(types))return 3;
 int id=btf__find_by_name_kind(types,argv[2],BTF_KIND_FUNC);
 if(id<=0){btf__free(types);return 4;}
 const btf_type *function=btf__type_by_id(types,id);
 const btf_type *prototype=btf__type_by_id(types,function->type);
 if(!prototype||!btf_is_func_proto(prototype)){btf__free(types);return 5;}
 int result=btf__resolve_type(types,prototype->type);
 const btf_type *returned=result>0?btf__type_by_id(types,result):nullptr;
 if(!returned||!btf_is_int(returned)){btf__free(types);return 6;}
 std::puts("object,function,return_bits,return_signed,parameters");
 std::printf("%s,%s,%u,%u,%u\n",argv[3],argv[2],returned->size*8,
             unsigned(bool(btf_int_encoding(returned)&BTF_INT_SIGNED)),btf_vlen(prototype));
 btf__free(types);return 0;
}
