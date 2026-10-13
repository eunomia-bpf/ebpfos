// SPDX-License-Identifier: GPL-2.0-only
// Host capability checks; no verifier or execution claim.
#include "../idioms/buffer_size_arguments.h"
#include <cassert>
#include <cstdio>
#include <fstream>
static bool capability(unsigned complete,unsigned incomplete) {
  auto *raw=btf__new_empty();assert(raw);
  int word=btf__add_int(raw,"unsigned int",4,0);assert(word>0);
  for(unsigned i=0;i<complete+incomplete;++i) {
    assert(btf__add_struct(raw,"bpf_subprog_arg_info",8)>0);
    assert(!btf__add_field(raw,"mem_size_reg",word,0,0));
    if(i<complete)assert(!btf__add_field(raw,"user_address",word,32,0));
  }
  __u32 bytes;const void *data=btf__raw_data(raw,&bytes);assert(data);
  const char *path="capability.btf";
  {std::ofstream file(path,std::ios::binary);file.write(static_cast<const char *>(data),bytes);}
  ebpfos::BTF image(path);assert(image.data);
  bool result=ebpfos::hasBufferSizeArguments(image);
  btf__free(raw);std::remove(path);return result;
}
int main() {
  assert(!capability(0,0));assert(capability(1,0));
  assert(capability(2,0));assert(!capability(1,1));
  assert(!capability(0,2));
  std::puts("BUFFER_ADDRESS_CAPABILITIES cases=5 all_candidates_required=1");
}
