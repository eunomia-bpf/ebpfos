/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include "abi.h"
#define PROTO_BPF 1
#include "hold.h"
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; } state __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_HASH]; int (*max_entries)[2]; __u32 *key; __u32 *value; } binding __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[2]; __u32 *key; struct continuation *value; } payload __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[2]; __u32 *key; struct observations *value; } report __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct hold_control *value; } hold __attribute__((section(".maps")));
static void *(*lookup)(void *,const void *)=(void *)BPF_FUNC_map_lookup_elem;
static __attribute__((always_inline)) inline long record_publish(unsigned key,const struct continuation *c,__u64 flags) {
 __u32 binding_key=flags?1:0;
 flags=flags==2?BPF_ANY:flags;
 long status=((long (*)(void *,const void *,const void *,__u64))BPF_FUNC_map_update_elem)(&payload,&key,c,BPF_ANY);
 if(status)return status;
 return ((long (*)(void *,const void *,const void *,__u64))BPF_FUNC_map_update_elem)(&binding,&binding_key,&key,flags);
}
static __attribute__((always_inline)) inline long record_restore(unsigned key,const struct continuation *c) {
 return ((long (*)(void *,const void *,const void *,__u64))BPF_FUNC_map_update_elem)(&payload,&key,c,BPF_ANY);
}
static __attribute__((always_inline)) inline void record_claim(unsigned key,const struct continuation *c) {(void)key;(void)c;}
#include "steps.h"
__attribute__((section("tc"),used)) unsigned component(struct __sk_buff *ctx) {
 __u32 zero=0,actor=ctx->cb[2],binding_key=ctx->cb[3],key=2;struct shared_state *s=lookup(&state,&zero);__u32 *bound=lookup(&binding,&binding_key);if(bound)key=*bound;struct continuation *c=lookup(&payload,&key);struct observations *r=lookup(&report,&actor);struct hold_control *h=lookup(&hold,&zero);
 if(!s || !h || !r)return 0;
 *r=(struct observations){0};r->operation=ctx->mark;r->entry_slot=key;r->execution_cpu=((__u32 (*)(void))BPF_FUNC_get_smp_processor_id)();
 r->returned=step(s,c,h,r,ctx->mark,ctx->cb[0],ctx->cb[1],key);return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
