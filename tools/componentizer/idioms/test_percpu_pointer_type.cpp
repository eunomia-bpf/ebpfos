// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_pointer_type.h"
#include <cassert>
#include <cstdio>
#include <unistd.h>
int main() {
  auto *raw=btf__new_empty();assert(raw);
  int object=btf__add_struct(raw,"object",8);assert(object>0);
  int plain=btf__add_ptr(raw,object);assert(plain>0);
  int tag=btf__add_type_tag(raw,"percpu",object);assert(tag>0);
  int qualified=btf__add_ptr(raw,tag);assert(qualified>0);
  int alias=btf__add_typedef(raw,"cpu_pointer",qualified);assert(alias>0);
  int constant=btf__add_const(raw,alias);assert(constant>0);
  int deeper=btf__add_ptr(raw,qualified);assert(deeper>0);
  int outer=btf__add_type_tag(raw,"percpu",plain);assert(outer>0);
  int rcu=btf__add_type_tag(raw,"rcu",object);assert(rcu>0);
  int rcuPointer=btf__add_ptr(raw,rcu);assert(rcuPointer>0);
  int constObject=btf__add_const(raw,object);assert(constObject>0);
  int constTag=btf__add_type_tag(raw,"percpu",constObject);assert(constTag>0);
  int constPointer=btf__add_ptr(raw,constTag);assert(constPointer>0);
  struct Case {const char *name;unsigned id;bool expected;};
  const Case cases[]={
    {"plain",unsigned(plain),false},{"immediate_cpu",unsigned(qualified),true},
    {"typedef",unsigned(alias),true},{"const_pointer",unsigned(constant),true},
    {"deeper_cpu",unsigned(deeper),false},{"outer_tag",unsigned(outer),false},
    {"rcu_only",unsigned(rcuPointer),false},{"const_pointee",unsigned(constPointer),true},
    {"object",unsigned(object),false},{"invalid",unsigned(btf__type_cnt(raw)+10),false},
  };
  char path[]="/tmp/u-percpu-type-XXXXXX";int fd=mkstemp(path);assert(fd>=0);
  unsigned size=0;auto *bytes=btf__raw_data(raw,&size);assert(bytes && size);
  assert(write(fd,bytes,size)==size);assert(close(fd)==0);btf__free(raw);
  unsigned errors=0;
  {
    ebpfos::BTF image(path);assert(image.data);
    for(const auto &c:cases) {
      bool actual=ebpfos::native_set::kernelCpuPointer(image,c.id),pass=actual==c.expected;
      printf("%s,%d,%d\n",c.name,actual,pass);errors+=!pass;
    }
  }
  assert(unlink(path)==0);
  printf("PERCPU_POINTER_TYPE_CONTROLS %zu errors=%u\n",sizeof(cases)/sizeof(cases[0]),errors);
  return errors?1:0;
}
