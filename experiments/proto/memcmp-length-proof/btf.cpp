// SPDX-License-Identifier: GPL-2.0-only
// Report actual emitted function linkage; no verifier or bytecode mutation.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 auto *b=btf__parse_elf(argv[1],nullptr);
 if(libbpf_get_error(b))return 3;
 puts("type_id,name,linkage");
 for(unsigned i=1;i<btf__type_cnt(b);++i) {
  auto *t=btf__type_by_id(b,i);
  if(btf_is_func(t))printf("%u,%s,%u\n",i,btf__name_by_offset(b,t->name_off),btf_vlen(t));
 }
 btf__free(b);
}
