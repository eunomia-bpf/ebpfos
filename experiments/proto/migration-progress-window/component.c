/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
#define PROTO_BPF 1
#include "hold.h"
#include "steps.h"
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; } state __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct migration_progress *value; } journal __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct hold_control *value; } hold __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[2]; __u32 *key; struct observations *value; } report __attribute__((section(".maps")));
static void *(*lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;
__attribute__((section("tc"), used)) unsigned component(struct __sk_buff *ctx) {
 __u32 zero=0,actor=ctx->cb[2];
 struct shared_state *s=lookup(&state,&zero);
 struct migration_progress *j=lookup(&journal,&zero);
 struct hold_control *h=lookup(&hold,&zero);
 struct observations *r=lookup(&report,&actor);
 if (!s || !j || !h || !r) return 0;
 r->operation=ctx->mark;
 r->execution_cpu=((__u32 (*)(void))BPF_FUNC_get_smp_processor_id)();
 r->returned=step(s,j,h,r,ctx->mark,ctx->cb[0]);
 return 0;
}
__attribute__((section("license"), used)) char component_license[]="GPL";
