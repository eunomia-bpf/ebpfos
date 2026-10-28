/* SPDX-License-Identifier: GPL-2.0-only */
/* Keep the parsed base raw until a split copy builds its string index.
 * Large raw storage makes the observed borrowed-string lifetime bug visible. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void)
{
 struct btf *builder=btf__new_empty();assert(!libbpf_get_error(builder));
 for(int i=0;i<20000;++i){char name[96];snprintf(name,sizeof(name),"base_scalar_name_to_keep_in_raw_storage_%d",i);assert(btf__add_int(builder,name,4,BTF_INT_SIGNED)>0);}
 int field=btf__add_int(builder,"shared_field",4,BTF_INT_SIGNED);assert(field>0);
 struct btf *source=btf__new_empty_split(builder);assert(!libbpf_get_error(source));
 assert(btf__add_struct(source,"shared_field",4)>0);assert(!btf__add_field(source,"shared_field",field,0,0));
 __u32 base_size,source_size;const void *base_bytes=btf__raw_data(builder,&base_size),*source_bytes=btf__raw_data(source,&source_size);
 struct btf *base=btf__new(base_bytes,base_size);assert(!libbpf_get_error(base));
 struct btf *input=btf__new_split(source_bytes,source_size,base);assert(!libbpf_get_error(input));
 struct btf *output=btf__new_empty_split(base);assert(!libbpf_get_error(output));
 int first=btf__type_cnt(base);
 for(int id=first;id<(int)btf__type_cnt(input);++id){int added=btf__add_type(output,input,btf__type_by_id(input,id));assert(added==id);}
 const struct btf_type *record=btf__type_by_id(output,first);assert(!strcmp(btf__name_by_offset(output,record->name_off),"shared_field"));
 assert(!strcmp(btf__name_by_offset(output,btf_members(record)[0].name_off),"shared_field"));
 assert(btf__type_cnt(output)==btf__type_cnt(input));
 puts("shared base clone passed");btf__free(output);btf__free(input);btf__free(base);btf__free(source);btf__free(builder);return 0;
}
