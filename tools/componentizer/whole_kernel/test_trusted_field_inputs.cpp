// SPDX-License-Identifier: GPL-2.0-only
#include "trusted_field_inputs.h"
#include <cassert>
#include <fstream>
int main(int argc,char **argv) {
  assert(argc==2);
  auto *data=btf__new_empty();assert(!libbpf_get_error(data));
  unsigned leaf=btf__add_struct(data,"leaf",8);
  unsigned other=btf__add_struct(data,"other",8);
  unsigned leafPtr=btf__add_ptr(data,leaf),otherPtr=btf__add_ptr(data,other);
  unsigned middle=btf__add_struct(data,"middle",16);
  assert(btf__add_field(data,"leaf",leafPtr,64,0)==0);
  unsigned middlePtr=btf__add_ptr(data,middle);
  unsigned root=btf__add_struct(data,"root",16);
  assert(btf__add_field(data,"middle",middlePtr,0,0)==0);
  assert(btf__add_field(data,"unchecked",leafPtr,64,0)==0);
  assert(btf__add_struct(data,"root__safe_trusted_or_null",8)>0);
  assert(btf__add_field(data,"middle",middlePtr,0,0)==0);
  assert(btf__add_struct(data,"middle__safe_trusted",8)>0);
  assert(btf__add_field(data,"leaf",leafPtr,0,0)==0);
  unsigned wrong=btf__add_struct(data,"wrong",8);
  assert(btf__add_field(data,"leaf",leafPtr,0,0)==0);
  assert(btf__add_struct(data,"wrong__safe_trusted",8)>0);
  assert(btf__add_field(data,"leaf",otherPtr,0,0)==0);
  unsigned absent=btf__add_struct(data,"absent",8);
  assert(btf__add_field(data,"leaf",leafPtr,0,0)==0);
  assert(btf__add_struct(data,"absent__safe_trusted",8)>0);
  assert(btf__add_field(data,"missing",leafPtr,0,0)==0);
  unsigned cycle=btf__add_struct(data,"cycle",8);
  unsigned cyclePtr=btf__add_ptr(data,cycle);
  assert(btf__add_struct(data,"loop",8)>0);
  unsigned loop=btf__type_cnt(data)-1;
  assert(btf__add_field(data,"next",cyclePtr,0,0)==0);
  assert(btf__add_struct(data,"loop__safe_trusted",8)>0);
  assert(btf__add_field(data,"next",cyclePtr,0,0)==0);
  unsigned embedded=btf__add_struct(data,"embedded",24);
  assert(btf__add_field(data,"value",leaf,128,0)==0);
  unsigned outer=btf__add_struct(data,"outer",32);
  assert(btf__add_field(data,"inside",embedded,64,0)==0);
  unsigned qualified=btf__add_const(data,leaf);
  unsigned readonly=btf__add_struct(data,"readonly",8);
  assert(btf__add_field(data,"value",qualified,0,0)==0);
  unsigned outside=btf__add_struct(data,"outside",8);
  assert(btf__add_field(data,"value",leaf,64,0)==0);
  __u32 length=0;auto *raw=btf__raw_data(data,&length);assert(raw);
  std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(raw),length);
  btf__free(data);ebpfos::BTF image(argv[1]);assert(image.data);
  auto path=ebpfos::trustedInputPath(image,root,leaf);assert(path && path->size()==2);
  assert((*path)[0].offset==0 && (*path)[0].nullable);
  assert((*path)[1].offset==8 && !(*path)[1].nullable);
  assert(ebpfos::trustedInputPath(image,root,root)->empty());
  assert(!ebpfos::trustedInputPath(image,wrong,leaf));
  assert(!ebpfos::trustedInputPath(image,absent,leaf));
  assert(!ebpfos::trustedInputPath(image,leaf,root));
  assert(!ebpfos::trustedInputPath(image,loop,leaf));
  assert(ebpfos::embeddedInputOffset(image,embedded,leaf)==16);
  assert(ebpfos::embeddedInputOffset(image,outer,leaf)==24);
  assert(ebpfos::embeddedInputOffset(image,leaf,leaf)==0);
  assert(!ebpfos::embeddedInputOffset(image,root,leaf));
  assert(!ebpfos::embeddedInputOffset(image,readonly,leaf));
  assert(!ebpfos::embeddedInputOffset(image,outside,leaf));
  return 0;
}
