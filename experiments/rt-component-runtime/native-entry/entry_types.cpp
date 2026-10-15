// SPDX-License-Identifier: GPL-2.0-only
// Describe attachment prototypes from the actual execution image for reports.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdio>
int main(int argc,char **argv)
{
 if(argc<3)return 2;
 btf *types=btf__parse(argv[1],nullptr);
 if(libbpf_get_error(types))return 3;
 std::puts("function,btf_id,prototype,arguments,return_type");
 for(int i=2;i<argc;++i){
  int id=btf__find_by_name_kind(types,argv[i],BTF_KIND_FUNC);
  if(id<1){btf__free(types);return 4;}
  const auto *function=btf__type_by_id(types,id);
  const auto *prototype=btf__type_by_id(types,function->type);
  if(!prototype||!btf_is_func_proto(prototype)){btf__free(types);return 5;}
  std::printf("%s,%d,%u,%u,%u\n",argv[i],id,function->type,btf_vlen(prototype),prototype->type);
 }
 btf__free(types);return 0;
}
