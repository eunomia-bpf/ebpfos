/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
#include "layout.h"
#define GENERATION 0
#include "step.h"
struct state_map { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; };
struct report_map { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct observations *value; };
struct state_map state __attribute__((section(".maps")));
struct report_map report __attribute__((section(".maps")));
static void *(*lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;
__attribute__((noinline)) __u64 version_count(__u64 delta) {
 __u32 key = 0; struct shared_state *s = lookup(&state, &key); struct observations *r = lookup(&report, &key);
 if (!s || !r) return 0;
 return step_effect(s, r, delta);
}
__attribute__((section("tc"), used)) unsigned component(struct __sk_buff *ctx) {
 __u64 result = version_count((__u64)ctx->cb[0] | ((__u64)ctx->cb[1] << 32));
 __u32 key = 0; struct observations *r = lookup(&report, &key);
 if (r) r->returned = result;
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
