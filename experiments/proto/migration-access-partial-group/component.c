/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include "abi.h"
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; } state __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_HASH]; int (*max_entries)[1]; __u32 *key; struct continuation *value; } pending __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct observations *value; } report __attribute__((section(".maps")));
static void *(*lookup)(void *,const void *)=(void *)BPF_FUNC_map_lookup_elem;
static __attribute__((always_inline)) inline long record_publish(unsigned key,const struct continuation *c) {
 return ((long (*)(void *,const void *,const void *,__u64))BPF_FUNC_map_update_elem)(&pending,&key,c,BPF_ANY);
}
#include "steps.h"
__attribute__((section("tc"),used)) unsigned component(struct __sk_buff *ctx) {
 __u32 zero=0,key=ctx->cb[2];struct shared_state *s=lookup(&state,&zero);struct continuation *c=lookup(&pending,&key);struct observations *r=lookup(&report,&zero);
 if(!s || !r)return 0;*r=(struct observations){0};r->operation=ctx->mark;
 r->execution_cpu=((__u32 (*)(void))BPF_FUNC_get_smp_processor_id)();r->returned=step(s,c,r,ctx->mark,key,ctx->cb[0],ctx->cb[1]);return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
