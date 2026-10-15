// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv){if(argc!=2)return 2;auto *b=btf__parse(argv[1],nullptr);if(libbpf_get_error(b))return 3;unsigned functions=0,parameters=0,unnamed=0;for(unsigned id=1;id<btf__type_cnt(b);id++){auto *f=btf__type_by_id(b,id);if(!btf_is_func(f)||btf_vlen(f)!=BTF_FUNC_GLOBAL)continue;auto *name=btf__name_by_offset(b,f->name_off);if(strncmp(name,"sched_body_",11)&&strcmp(name,"set_generation"))continue;auto *p=btf__type_by_id(b,f->type);if(!btf_is_func_proto(p))return 4;functions++;for(unsigned i=0;i<btf_vlen(p);i++){parameters++;auto *arg=btf_params(p)+i;unnamed+=!arg->name_off||!*btf__name_by_offset(b,arg->name_off);}}printf("global_functions,parameters,unnamed_parameters\n%u,%u,%u\n",functions,parameters,unnamed);btf__free(b);return functions==64?0:5;}
