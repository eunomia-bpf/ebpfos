// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cassert>
#include <cstdio>
#include <fstream>
int main(int argc,char **argv) {
  assert(argc==3);auto *b=btf__new_empty();assert(!libbpf_get_error(b));
  assert(!btf__set_pointer_size(b,8));
  auto word=btf__add_int(b,"unsigned long",8,0);
  auto node=btf__add_struct(b,"node",8);assert(!btf__add_field(b,"value",word,0,0));
  auto tag=btf__add_type_tag(b,"rcu",node);auto pointer=btf__add_ptr(b,tag);
  auto area=btf__add_struct(b,"__percpu_layout",16);
  assert(!btf__add_field(b,"cpu_hook",pointer,0,0));assert(!btf__add_field(b,"count",word,64,0));
  auto root=btf__add_var(b,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,area);
  auto array=btf__add_array(b,word,word,2);
  auto offsets=btf__add_var(b,"__per_cpu_offset",BTF_VAR_GLOBAL_ALLOCATED,array);
  auto symbol=btf__add_var(b,"cpu_hook",BTF_VAR_GLOBAL_ALLOCATED,pointer);
  auto scalar=btf__add_var(b,"count",BTF_VAR_GLOBAL_ALLOCATED,word);
  assert(btf__add_datasec(b,".data..percpu",16)>0);assert(!btf__add_datasec_var_info(b,root,0,16));
  assert(btf__add_datasec(b,argv[2][0]=='r'?".data..ro_after_init":".data",16)>0);
  assert(!btf__add_datasec_var_info(b,offsets,0,16));
  __u32 size=0;auto *raw=btf__raw_data(b,&size);assert(raw);
  std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(raw),size);
  printf("%d %d %d %d %d\n",symbol,pointer,scalar,word,area);btf__free(b);
}
