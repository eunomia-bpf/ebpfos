// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: report the observed canonical/execution atomic descriptor IDs.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv){if(argc!=3)return 2;puts("domain,id,kind,name,arguments");for(int n=1;n<argc;++n){struct btf *b=btf__parse(argv[n],NULL);if(libbpf_get_error(b))return 3;for(unsigned i=1;i<btf__type_cnt(b);++i){const struct btf_type *t=btf__type_by_id(b,i);const char *name=btf__name_by_offset(b,t->name_off);if(i!=33059 && strcmp(name,"bpf_ebpfos_kop_atomic64"))continue;const struct btf_type *proto=btf_is_func(t)?btf__type_by_id(b,t->type):NULL;printf("%s,%u,%u,%s,%d\n",n==1?"canonical":"execution",i,btf_kind(t),name,proto?(int)btf_vlen(proto):-1);}btf__free(b);}return 0;}
