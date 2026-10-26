// SPDX-License-Identifier: GPL-2.0-only
/* Emit the actual cold observer's variable declaration and lifecycle enum. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdarg.h>
#include <stdio.h>
static void output(void *context,const char *format,va_list arguments)
{vfprintf(static_cast<FILE *>(context),format,arguments);}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 struct btf *types=btf__parse(argv[1],NULL);
 if(libbpf_get_error(types))return 1;
 int variable=btf__find_by_name_kind(types,"system_state",BTF_KIND_VAR);
 int state=btf__find_by_name_kind(types,"system_states",BTF_KIND_ENUM);
 if(state<0)state=btf__find_by_name_kind(types,"system_states",BTF_KIND_ENUM64);
 if(variable<0||state<0){btf__free(types);return 1;}
 unsigned value=btf__type_by_id(types,variable)->type;
 struct btf_dump *dump=btf_dump__new(types,output,stdout,NULL);
 if(libbpf_get_error(dump)){btf__free(types);return 1;}
 puts("/* Actual target BTF, including any generated storage wrapper. */\n#pragma once");
 int error=btf_dump__dump_type(dump,state);
 if(!error)error=btf_dump__dump_type(dump,value);
 struct btf_dump_emit_type_decl_opts options{};
 options.sz=sizeof(options);options.field_name="system_state";
 if(!error){printf("extern ");error=btf_dump__emit_type_decl(dump,value,&options);puts(" __ksym;");}
 if(!error)puts("_Static_assert(sizeof(system_state)==sizeof(enum system_states),\"kernel lifecycle storage extent\");");
 btf_dump__free(dump);btf__free(types);return error?1:0;
}
