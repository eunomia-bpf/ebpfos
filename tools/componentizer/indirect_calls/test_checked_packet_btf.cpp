// SPDX-License-Identifier: GPL-2.0-only
// Mutate only test-image argument descriptions. No registered kernel BTF is
// changed; the production importer must refuse unsafe contract drift.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstring>
#include <fstream>
#include <iostream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  auto *btf=btf__parse(argv[1],nullptr);if(libbpf_get_error(btf))return 2;
  bool ordinary=!strcmp(argv[2],"ordinary"),missing=!strcmp(argv[2],"missing"),ignored=!strcmp(argv[2],"ignored");
  if(!ordinary && !missing && !ignored)return 2;
  int pointer=btf__add_str(btf,ordinary ? "scratch" : "buffer__ign"),
    size=btf__add_str(btf,ordinary ? "count__sz" : "bytes");
  if(pointer<0 || size<0)return 2;unsigned changed=0;
  for(unsigned id=1;id<btf__type_cnt(btf);++id) {
    auto *type=const_cast<btf_type *>(btf__type_by_id(btf,id));
    if(!btf_is_func_proto(type) || btf_vlen(type)<2)continue;
    unsigned count=btf_vlen(type);auto *parameters=btf_params(type);
    if(strcmp(btf__name_by_offset(btf,parameters[count-2].name_off),"packet") ||
       strcmp(btf__name_by_offset(btf,parameters[count-1].name_off),"packet__sz"))continue;
    if(ordinary || ignored)parameters[count-2].name_off=pointer;
    if(ordinary || missing)parameters[count-1].name_off=size;
    ++changed;
  }
  if(!changed)return 1;
  __u32 bytes=0;auto *raw=btf__raw_data(btf,&bytes);if(!raw)return 1;
  std::ofstream output(argv[3],std::ios::binary);output.write((const char *)raw,bytes);if(!output)return 1;
  std::cout<<"{\"changed_prototypes\":"<<changed<<"}\n";btf__free(btf);
}
