// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Test anchors only. Every leaf uses ordinary BTF-sized memory/arg:nonnull;
 * no verifier-scope option or added check runs in an original leaf body. */
#define EPOCH_BPF
#define EPOCH_ARGUMENT __attribute__((btf_decl_tag("arg:nonnull")))
#include "../../formal/Instances/Examples/epoch_words.c"
#define SEC(name) __attribute__((section(name),used))
#define __uint(name,value) int (*name)[value]
#define __type(name,value) value *name
struct {__uint(type,2);__uint(max_entries,1);__type(key,epoch_u32);__type(value,union epoch_payload);} payload SEC(".maps");
static void *(*lookup)(void *,const void *)=(void *)1;
SEC("socket") int load_epoch_old(void *context)
{(void)context;epoch_u32 key=0;union epoch_payload *p=lookup(&payload,&key);if(!p)return 0;return epoch_old_key(&p->old);}
SEC("socket") int load_epoch_new(void *context)
{(void)context;epoch_u32 key=0;union epoch_payload *p=lookup(&payload,&key);if(!p)return 0;return epoch_new_key(&p->new);}
SEC("socket") int write_epoch_new(void *context)
{(void)context;epoch_u32 key=0;union epoch_payload *p=lookup(&payload,&key);if(!p)return 0;epoch_new_write(&p->new,p->new.key+1);return epoch_new_key(&p->new);}
char LICENSE[] SEC("license")="GPL";
