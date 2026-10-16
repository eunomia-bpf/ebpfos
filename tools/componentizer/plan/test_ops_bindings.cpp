// SPDX-License-Identifier: GPL-2.0-only
// Build BTF fixtures; the driver also compiles and executes the emitted C.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cassert>
#include <cstdio>
int main(int argc, char **argv) {
  assert(argc==2);
  btf *types=btf__new_empty(); assert(!libbpf_get_error(types));
  assert(!btf__set_pointer_size(types,8));
  auto integer=btf__add_int(types,"int",4,BTF_INT_SIGNED); assert(integer>0);
  auto wide=btf__add_int(types,"unsigned long",8,0); assert(wide>0);
  auto a=btf__add_struct(types,"object_a",8); assert(a>0);
  assert(!btf__add_field(types,"value",wide,0,0));
  auto b=btf__add_struct(types,"object_b",8); assert(b>0);
  assert(!btf__add_field(types,"value",wide,0,0));
  auto pointerA=btf__add_ptr(types,a), pointerB=btf__add_ptr(types,b);
  auto prototype=[&](const char *name,unsigned pointer) {
    int id=btf__add_func_proto(types,integer); assert(id>0);
    assert(!btf__add_func_param(types,name,pointer));
    assert(!btf__add_func_param(types,"address",wide)); return id;
  };
  auto slot=prototype("",pointerA);
  auto first=btf__add_func(types,"first_version",BTF_FUNC_GLOBAL,prototype("object",pointerA)); assert(first>0);
  auto second=btf__add_func(types,"second_version",BTF_FUNC_GLOBAL,prototype("renamed",pointerA)); assert(second>0);
  assert(btf__add_func(types,"wrong_pointer",BTF_FUNC_GLOBAL,prototype("other",pointerB))>0);
  auto tagged=btf__add_func(types,"tagged",BTF_FUNC_GLOBAL,prototype("object",pointerA)); assert(tagged>0);
  assert(btf__add_decl_tag(types,"arg:nonnull",tagged,0)>0);
  assert(btf__add_func(types,"named_contract",BTF_FUNC_GLOBAL,prototype("object__sz",pointerA))>0);
  assert(btf__add_func(types,"ambiguous",BTF_FUNC_GLOBAL,slot)>0);
  assert(btf__add_func(types,"ambiguous",BTF_FUNC_GLOBAL,slot)>0);
  auto pointer=btf__add_ptr(types,slot); assert(pointer>0);
  auto record=btf__add_struct(types,"diagnostic_ops",32); assert(record>0);
  assert(!btf__add_field(types,"flags",wide,0,0));
  assert(!btf__add_field(types,"first",pointer,64,0));
  assert(!btf__add_field(types,"second",pointer,128,0));
  assert(!btf__add_field(types,"context",pointerA,192,0));
  assert(btf__add_struct(types,"overlapping_ops",8)>0);
  assert(!btf__add_field(types,"first",pointer,0,0));
  assert(!btf__add_field(types,"second",pointer,0,0));
  assert(btf__add_struct(types,"bitfield_ops",8)>0);
  assert(!btf__add_field(types,"first",pointer,0,32));
  unsigned size;auto *raw=btf__raw_data(types,&size);
  auto *file=fopen(argv[1],"wb"); assert(file&&fwrite(raw,1,size,file)==size&&!fclose(file));
  btf__free(types);
}
