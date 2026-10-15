// SPDX-License-Identifier: GPL-2.0-only
// Generic class PoC executor; loads and runs the generated BPF entry.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include "field_authority.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct load {const struct btf *types;struct ebpfos_field_authority *fields;};
static int prepare(struct bpf_program *p,struct bpf_prog_load_opts *o,long cookie){struct load *l=(void*)cookie;(void)p;o->prog_flags|=BPF_F_SLEEPABLE;return ebpfos_field_authority_prepare(l->types,o,l->fields);}
extern void oracle(unsigned,unsigned long,unsigned long *);
int main(int argc,char **argv){
 if(argc!=5)return 2;struct load load={0};int error=ebpfos_field_authority_open(argv[2],&load.fields);if(error)return 3;
 LIBBPF_OPTS(libbpf_prog_handler_opts,h,.cookie=(long)&load,.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,0,&h);if(handler<0)return 4;
 char *log=calloc(1,8<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log,.kernel_log_size=8<<20,.kernel_log_level=2);
 struct bpf_object *object=bpf_object__open_file(argv[1],&open);if(libbpf_get_error(object))return 5;
 load.types=bpf_object__btf(object);error=bpf_object__load(object);FILE *out=fopen(argv[3],"w");if(!out)return 6;fputs(log,out);fclose(out);printf("load_rc=%d\n",error);if(error)return 7;
 struct bpf_program *p=bpf_object__next_program(object,NULL);unsigned kind=strtoul(argv[4],NULL,10),pairs=0;unsigned long state=0x123456789abcdefUL;
 for(unsigned i=0;i<4096;i++){
  state^=state<<13;state^=state>>7;state^=state<<17;unsigned long ctx[38]={state},expected[3]={0};if(kind<4)oracle(kind,state,expected);
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=ctx,.ctx_size_in=sizeof(ctx));error=bpf_prog_test_run_opts(bpf_program__fd(p),&run);if(error||run.retval){printf("run=%u error=%d retval=%u\n",i,error,run.retval);return 8;}
  if(kind<4)for(unsigned j=0;j<3;j++)if(ctx[22+j]!=expected[j]){printf("mismatch=%u word=%u native=%lu compiled=%lu\n",i,j,expected[j],ctx[22+j]);return 9;}
  pairs++;
 }
 printf("kind=%u bpf_pairs=%u mismatches=0\n",kind,pairs);bpf_object__close(object);libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(load.fields);free(log);return 0;
}
