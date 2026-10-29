// SPDX-License-Identifier: GPL-2.0-only
/* Emit the actual prototype's type closure through libbpf, without C parsing. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
static unsigned int record_type(const struct btf *types,unsigned int id)
{
 const struct btf_type *type;
 while(id) {
  type=btf__type_by_id(types,id);
  if(!type)return 0;
  if(btf_is_ptr(type)||btf_is_mod(type)||btf_is_typedef(type)||btf_is_type_tag(type))id=type->type;
  else return id;
 }
 return 0;
}
static void output(void *context,const char *format,va_list arguments)
{vfprintf(context,format,arguments);}
int main(int argc,char **argv)
{
 struct btf *types;
 struct btf_dump *dump;
 unsigned int id, selected = 0;
 int error;
 if (argc < 3) return 2;
 types = btf__parse(argv[1],NULL);
 if (libbpf_get_error(types)) return 1;
 dump=btf_dump__new(types,output,stdout,NULL);
 if (libbpf_get_error(dump)) {btf__free(types);return 1;}
 for (int argument=2;argument<argc;++argument) {
 selected=0;
 for (id=1;id<btf__type_cnt(types);++id) {
  const struct btf_type *type=btf__type_by_id(types,id);
  if (btf_kind(type)!=BTF_KIND_FUNC || strcmp(argv[argument],btf__name_by_offset(types,type->name_off))) continue;
  if (selected) {btf_dump__free(dump);btf__free(types);return 1;}
  selected=type->type;
 }
 if (!selected) {btf_dump__free(dump);btf__free(types);return 1;}
 {
  const struct btf_type *prototype=btf__type_by_id(types,selected);
  const struct btf_param *parameters=btf_params(prototype);
  error=prototype->type?btf_dump__dump_type(dump,prototype->type):0;
  for(id=0;!error&&id<btf_vlen(prototype);++id)
   if(parameters[id].type)error=btf_dump__dump_type(dump,record_type(types,parameters[id].type));
 }
 if (error) break;
 }
 btf_dump__free(dump);btf__free(types);return error?1:0;
}
