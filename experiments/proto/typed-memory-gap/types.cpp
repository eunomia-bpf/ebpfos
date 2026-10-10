#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <initializer_list>
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  auto *btf=btf__parse(argv[1],nullptr);if(libbpf_get_error(btf))return 1;
  for(auto *name:{"memory_control_ctx","device","task_struct","list_head","bpf_lru_list","bpf_lru_node"}) {
    int id=btf__find_by_name_kind(btf,name,BTF_KIND_STRUCT);printf("%s id=%d",name,id);
    if(id>0) {auto *t=btf__type_by_id(btf,id);printf(" size=%u fields=%u",t->size,btf_vlen(t));
      auto *m=btf_members(t);for(unsigned i=0;i<btf_vlen(t);++i)
        printf(" %s@%u",btf__name_by_offset(btf,m[i].name_off),btf_member_bit_offset(t,i)/8);}
    puts("");
  }
  btf__free(btf);
}
