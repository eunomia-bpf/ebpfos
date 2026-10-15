// SPDX-License-Identifier: GPL-2.0-only
// Read-only allocation metadata for test_static_storage_encoding.py.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdio>
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  auto *image=btf__parse(argv[1],nullptr);
  if(libbpf_get_error(image))return 3;
  for(unsigned id=1;id<btf__type_cnt(image);++id) {
    auto *section=btf__type_by_id(image,id);
    if(!btf_is_datasec(section))continue;
    for(unsigned i=0;i<btf_vlen(section);++i) {
      auto cell=btf_var_secinfos(section)[i];
      auto *variable=btf__type_by_id(image,cell.type);
      if(!variable || !btf_is_var(variable))return 4;
      std::printf("%s\t%u\t%s\t%u\t%u\t%u\t%lld\n",
          btf__name_by_offset(image,variable->name_off),cell.type,
          btf__name_by_offset(image,section->name_off),cell.offset,cell.size,
          variable->type,(long long)btf__resolve_size(image,variable->type));
    }
  }
  btf__free(image);return 0;
}
