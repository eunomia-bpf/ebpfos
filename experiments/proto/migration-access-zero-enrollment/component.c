/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include "abi.h"
#define PROTO_BPF 1
#include "hold.h"
#include "steps.h"
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; } state __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[2]; __u32 *key; struct continuation *value; } pending __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[2]; __u32 *key; struct observations *value; } report __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct hold_control *value; } hold __attribute__((section(".maps")));
static void *(*lookup)(void *,const void *)=(void *)BPF_FUNC_map_lookup_elem;
__attribute__((section("tc"),used)) unsigned component(struct __sk_buff *ctx) {
 __u32 zero=0,one=1,actor=ctx->cb[2],key=ctx->cb[3];struct shared_state *s=lookup(&state,&zero);struct continuation *c=lookup(&pending,&key);struct continuation *other=lookup(&pending,&one);struct observations *r=lookup(&report,&actor);struct hold_control *h=lookup(&hold,&zero);
 if(!s || !c || !other || !h || !r)return 0;
 *r=(struct observations){0};r->operation=ctx->mark;r->execution_cpu=((__u32 (*)(void))BPF_FUNC_get_smp_processor_id)();
 r->returned=step(s,c,other,h,r,ctx->mark,ctx->cb[0],ctx->cb[1]);return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
