// SPDX-License-Identifier: GPL-2.0-only
// Recover the test image's native metadata layout, without copying its BTF.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv){if(argc!=2)return 2;auto *btf=btf__parse(argv[1],nullptr);if(libbpf_get_error(btf))return 3;int id=btf__find_by_name_kind(btf,"bpf_prog_aux",BTF_KIND_STRUCT);if(id<0)return 4;auto *t=btf__type_by_id(btf,id);auto *members=btf_members(t);const char *names[]={"func_cnt","func","btf","func_info","func_info_cnt"};puts("/* Native metadata offsets from the exact test image's BTF. */");unsigned found=0;for(const char *name:names)for(unsigned i=0;i<btf_vlen(t);i++)if(!strcmp(name,btf__name_by_offset(btf,members[i].name_off))){unsigned bits=btf_member_bit_offset(t,i);if(bits%8)return 5;printf("#define AUX_%s %u\n",name,bits/8);found++;}btf__free(btf);return found==5?0:6;}
