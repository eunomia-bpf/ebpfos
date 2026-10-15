// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdio>
#include <cstring>
#include <utility>
#include <initializer_list>
static unsigned field(btf *b,const char *record,const char *name){int id=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT);if(id<1)return ~0U;auto *t=btf__type_by_id(b,id);for(unsigned i=0;i<btf_vlen(t);i++)if(!strcmp(name,btf__name_by_offset(b,btf_members(t)[i].name_off)))return btf_member_bit_offset(t,i)/8;return ~0U;}
int main(int argc,char **argv){if(argc!=2)return 2;auto *b=btf__parse(argv[1],nullptr);if(libbpf_get_error(b))return 3;for(auto name:{"func_cnt","func","btf","func_info","func_info_cnt"}){auto offset=field(b,"bpf_prog_aux",name);if(offset==~0U)return 4;printf("#define AUX_%s %u\n",name,offset);}for(auto name:{"aux","bpf_func"}){auto offset=field(b,"bpf_prog",name);if(offset==~0U)return 5;printf("#define PROG_%s %u\n",name,offset);}auto offset=field(b,"task_struct","prev_cputime");if(offset==~0U)return 6;printf("#define TASK_prev %u\n",offset);for(auto name:{"utime","stime","lock"}){offset=field(b,"prev_cputime",name);if(offset==~0U)return 7;printf("#define PREV_%s %u\n",name,offset);}btf__free(b);return 0;}
