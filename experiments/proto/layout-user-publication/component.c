/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
#include "layout.h"
#include "maps.h"
#define GENERATION 0
#include "step.h"
#include "migration.h"
__attribute__((noinline)) __u64 version_write(__u64 delta) {
 __u32 key = 0; struct shared_state *s = lookup(&state, &key); struct observations *r = lookup(&report, &key);
 if (!s || !r) return 0;
 return step_write(s, r, delta);
}
__attribute__((noinline)) __u64 version_read(__u64 bias) {
 __u32 key = 0; struct shared_state *s = lookup(&state, &key); struct observations *r = lookup(&report, &key);
 if (!s || !r) return 0;
 return step_read(s, r, bias);
}
__attribute__((section("tc"), used)) unsigned component(struct __sk_buff *ctx) {
 __u32 key = 0;
 if (ctx->mark == 1) {
  struct shared_state *s = lookup(&state, &key); struct observations *r = lookup(&report, &key);
  if (s && r) step_migrate(s, r);
  return 0;
 }
 __u64 delta = (__u64)ctx->cb[0] | ((__u64)ctx->cb[1] << 32);
 __u64 written = version_write(delta), read = version_read(delta + 11);
 struct observations *r = lookup(&report, &key);
 if (r) { r->writer_return = written; r->reader_return = read; }
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
