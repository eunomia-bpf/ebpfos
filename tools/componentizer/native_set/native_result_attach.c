/* SPDX-License-Identifier: GPL-2.0-only */
/* A two-word native result can bind only through the checked entry service. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include "../idioms/field_authority.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
struct fields {const struct btf *types;struct ebpfos_field_authority *authority;};
static int prepare(struct bpf_program *p,struct bpf_prog_load_opts *o,long cookie)
{
 struct fields *f=(void *)cookie;(void)p;
 o->prog_flags&=~BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(f->types,o,f->authority);
}
int main(int argc,char **argv)
{
 if(argc!=5)return 2;
 struct fields fields={0};if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
 LIBBPF_OPTS(libbpf_prog_handler_opts,h,.cookie=(long)&fields,.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&h);
 if(handler<0)return 4;
 char *log=calloc(1,16<<20);LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log,.kernel_log_size=16<<20,.kernel_log_level=1);
 struct bpf_object *object=bpf_object__open_file(argv[1],&o);if(libbpf_get_error(object))return 5;
 fields.types=bpf_object__btf(object);struct bpf_program *p=bpf_object__next_program(object,NULL);
 if(!p || bpf_program__set_attach_target(p,0,argv[3]))return 6;
 int loaded=bpf_object__load(object);FILE *out=fopen(argv[4],"w");if(!out)return 7;fputs(log,out);fclose(out);
 if(loaded){printf("load_rc,%d\n",loaded);return 8;}
 int fd=bpf_link_create(bpf_program__fd(p),0,BPF_TRACE_REPLACE,NULL);int error=fd<0?-errno:0;
 printf("load_rc,0\ndirect_attach_rc,%d\n",error);
 bpf_object__close(object);libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(fields.authority);free(log);
 return error==-EOPNOTSUPP?0:9;
}
