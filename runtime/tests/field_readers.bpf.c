// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Ordinary verified subprograms. No bounds, version or permission test is
 * inserted into any field-access body. Load anchors are test drivers only.
 * field_key32, field_key64 and field_private32 rely on ordinary BTF-sized
 * global argument memory and the static arg:nonnull contract; no additional
 * verifier option or loop contract is needed by these bodies. The two stores
 * use writable original argument memory and write exactly their source field;
 * they need no additional verifier-scope option. */
#define FIELD_ARGUMENT_CONTRACT __attribute__((btf_decl_tag("arg:nonnull")))
#include "../../formal/Instances/Examples/field_readers.c"
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) value *name
struct {__uint(type,2);__uint(max_entries,1);__type(key,field_u32);__type(value,struct field_record);} records SEC(".maps");
static void *(*map_lookup)(void *,const void *)=(void *)1;

#define ANCHOR(NAME, READER) \
SEC("socket") int NAME(void *context) \
{ \
 (void)context;field_u32 key=0;struct field_record *record=map_lookup(&records,&key); \
 if(!record)return 0; \
 return READER(record); \
}
ANCHOR(load_field_key32,field_key32)
ANCHOR(load_field_private32,field_private32)
ANCHOR(load_field_key64,field_key64)
#undef ANCHOR
SEC("socket") int write_field_key32(void *context)
{
 (void)context;field_u32 key=0;struct field_record *record=map_lookup(&records,&key);
 if(!record)return 0;
 field_set_key32(record,record->private_word);return field_key32(record);
}
SEC("socket") int write_field_private32(void *context)
{
 (void)context;field_u32 key=0;struct field_record *record=map_lookup(&records,&key);
 if(!record)return 0;
 field_set_private32(record,record->private_word+1);return field_key32(record);
}
char LICENSE[] SEC("license")="GPL";
