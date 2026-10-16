/* SPDX-License-Identifier: GPL-2.0-only */
/* Host kernel-API model for comparing the actual old/new guard C sources. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <bpf/btf.h>
typedef uint32_t u32;
typedef uint64_t u64;
#define __weak __attribute__((weak))
#define __init
#define __ro_after_init
#define late_initcall(fn)
#define KSYM_NAME_LEN 128
#define GFP_KERNEL 0
#define IS_ERR_OR_NULL(p) (!(p))
#define smp_store_release(p, v) (*(p) = (v))
#define smp_load_acquire(p) (*(p))
#define READ_ONCE(v) (v)
#define pr_info(...) ((void)0)
static struct btf *model_btf;
static bool init_live = true, allocation_failure;
static unsigned int strong_function;
static unsigned int name_lookups, reverse_lookups;
static const struct btf_type *btf_type_by_id(const struct btf *b, u32 id) {return btf__type_by_id(b,id);}
static const char *btf_name_by_offset(const struct btf *b,u32 offset) {return btf__name_by_offset(b,offset);}
static u32 btf_nr_types(const struct btf *b) {return btf__type_cnt(b);}
static bool btf_type_is_func(const struct btf_type *t) {return BTF_INFO_KIND(t->info)==BTF_KIND_FUNC;}
static bool btf_type_is_func_proto(const struct btf_type *t) {return BTF_INFO_KIND(t->info)==BTF_KIND_FUNC_PROTO;}
static struct btf *bpf_get_btf_vmlinux(void) {return model_btf;}
static bool core_kernel_text(unsigned long address) {
 return address>=0x1000 && address<0x1800 &&
  (init_live || address<0x1600 || address>=0x1680);
}
static const struct {const char *name;unsigned long address;} symbols[]={
 {"alpha",0x1000},{"alias_alpha",0x1000},{"interior",0x1001},
 {"beta",0x1100},{"gamma",0x1200},{"delta",0x1300},
 {"variadic",0x1400},{"qualified",0x1500},{"init",0x1600},
 {"unlisted",0x1700},{"module",0x1800},{"data",0x4000},
};
static unsigned long kallsyms_lookup_name(const char *name) {
 ++name_lookups;
 for(unsigned i=0;i<sizeof(symbols)/sizeof(*symbols);i++)
  if(!strcmp(name,symbols[i].name))return symbols[i].address;
 return 0;
}
static const char *kallsyms_lookup(unsigned long address,unsigned long *size,
 unsigned long *offset,char **module,char *buffer) {
 ++reverse_lookups;
 for(unsigned i=0;i<sizeof(symbols)/sizeof(*symbols);i++) {
  if(i==1 || i==2)continue;
  if(address<symbols[i].address || address>=symbols[i].address+0x80)continue;
  *size=0x80;*offset=address-symbols[i].address;*module=address==0x1800?"module":NULL;
  strcpy(buffer,symbols[i].name);return buffer;
 }
 return NULL;
}
static void *kvcalloc(size_t n,size_t bytes,int flags) {
 (void)flags;return allocation_failure?NULL:calloc(n,bytes);
}
static void sort(void *base,size_t count,size_t size,int (*compare)(const void *,const void *),void *swap) {
 (void)swap;qsort(base,count,size,compare);
}
bool ebpfos_native_plain_call(u32 id) {return id!=strong_function;}
bool ebpfos_native_destructive_call(u32 id) {return id==strong_function;}
