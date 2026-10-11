/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
#include "layout.h"
#include "maps.h"
#define GENERATION 1
#include "step.h"
#ifdef READER
__attribute__((section("freplace/version_read"), used)) __u64 replacement(__u64 bias) {
 __u32 key = 0; struct shared_state *s = lookup(&state, &key); struct observations *r = lookup(&report, &key);
 if (!s || !r) return 0;
 return step_read(s, r, bias);
}
#else
__attribute__((section("freplace/version_write"), used)) __u64 replacement(__u64 delta) {
 __u32 key = 0; struct shared_state *s = lookup(&state, &key); struct observations *r = lookup(&report, &key);
 if (!s || !r) return 0;
 return step_write(s, r, delta);
}
#endif
__attribute__((section("license"), used)) char replacement_license[] = "GPL";
