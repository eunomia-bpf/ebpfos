/* SPDX-License-Identifier: GPL-2.0-only */
/* Duplicate BTF tags: exact source parameters, not a first-name lookup. */
#include <bpf/btf.h>
#include <stdio.h>

static int function(struct btf *btf, const char *name, int pointer)
{
  int prototype=btf__add_func_proto(btf,0);
  if (prototype<0 || btf__add_func_param(btf,"record",pointer)<0) return -1;
  return btf__add_func(btf,name,BTF_FUNC_GLOBAL,prototype);
}

int main(int argc,char **argv)
{
  if (argc!=2 && argc!=3) return 2;
  struct btf *btf=btf__new_empty();
  if (!btf) return 1;
  int word=btf__add_int(btf,"unsigned long",8,0);
  int first=btf__add_struct(btf,"record",8);
  if (word<0 || first<0 || btf__add_field(btf,"value",word,0,0)<0) return 1;
  int selected=btf__add_struct(btf,"record",16);
  if (selected<0 || btf__add_field(btf,"value",word,0,0)<0 ||
      btf__add_field(btf,"other",word,64,0)<0) return 1;
  int alias=btf__add_typedef(btf,"alias_record",selected);
  int old=btf__add_ptr(btf,first),pointer=btf__add_ptr(btf,selected);
  int alias_pointer=btf__add_ptr(btf,alias);
  if (old<0 || pointer<0 || alias_pointer<0 ||
      function(btf,"read",pointer)<0 || function(btf,"unused",old)<0 ||
      function(btf,"alias_read",alias_pointer)<0 ||
      function(btf,"conflict",old)<0 || function(btf,"write",pointer)<0) return 1;
  int parent=btf__add_struct(btf,"parent",8);
  if (parent<0 || btf__add_field(btf,"child",pointer,0,0)<0) return 1;
  int parent_pointer=btf__add_ptr(btf,parent);
  if (parent_pointer<0 || function(btf,"parent_clear",parent_pointer)<0) return 1;
  int mixed=btf__add_struct(btf,"mixed",16);
  if (mixed<0 || btf__add_field(btf,"old",old,0,0)<0 ||
      btf__add_field(btf,"current",pointer,64,0)<0) return 1;
  int mixed_pointer=btf__add_ptr(btf,mixed);
  if (mixed_pointer<0 || function(btf,"mixed_clear",mixed_pointer)<0) return 1;
  int returned=btf__add_struct(btf,"returned",24);
  if (returned<0 || btf__add_field(btf,"a",word,0,0)<0 ||
      btf__add_field(btf,"b",word,64,0)<0 ||
      btf__add_field(btf,"c",word,128,0)<0) return 1;
  if (argc==2) {
    int constructor=btf__add_func_proto(btf,returned);
    if (constructor<0 || btf__add_func_param(btf,"value",word)<0 ||
        btf__add_func(btf,"construct",BTF_FUNC_GLOBAL,constructor)<0) return 1;
    constructor=btf__add_func_proto(btf,returned);
    if (constructor<0 || btf__add_func_param(btf,"value",word)<0 ||
        btf__add_func_param(btf,"other",pointer)<0 ||
        btf__add_func(btf,"construct_other",BTF_FUNC_GLOBAL,constructor)<0) return 1;
  }
  unsigned size;
  const void *data=btf__raw_data(btf,&size);
  FILE *output=fopen(argv[1],"wb");
  if (!data || !output || fwrite(data,1,size,output)!=size || fclose(output)) return 1;
  btf__free(btf);
  return 0;
}
