/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef STEP
#define STEP 1
#endif
static __attribute__((always_inline)) inline long rt_min_inline(long x) { return x*17+73; }
static INTERNAL __attribute__((section(".noinstr.text"))) long rt_min_noinstr(long x) { return x+STEP; }
static INTERNAL long rt_min_bridge(long x) { return rt_min_noinstr(x); }
ENTRY long rt_min_a(long x) { return rt_min_bridge(x)+rt_min_inline(x); }
ENTRY long rt_min_b(long x) { return rt_min_bridge(x)+2; }
ENTRY long rt_min_c(long x) { return x+7; }
