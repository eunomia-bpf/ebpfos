/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
#include "steps.h"
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; } state __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[2]; __u32 *key; struct observations *value; } report __attribute__((section(".maps")));
static void *(*lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;
__attribute__((section("tc"), used)) unsigned component(struct __sk_buff *ctx) {
 __u32 key = 0, actor = ctx->cb[2];
 struct shared_state *s = lookup(&state, &key);
 struct observations *r = lookup(&report, &actor);
 if (!s || !r) return 0;
 r->operation = ctx->mark;
 r->execution_cpu = ((__u32 (*)(void))BPF_FUNC_get_smp_processor_id)();
 r->returned = step(s, r, ctx->mark, ctx->cb[0]);
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
