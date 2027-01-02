/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifdef NATIVE_ENTRY_NAMES
long rt_min_a(long) __asm__("rt_min_native_a");
long rt_min_b(long) __asm__("rt_min_native_b");
#endif
#ifndef STEP
#define STEP 1
#endif
static __attribute__((always_inline)) inline long rt_min_inline(long x) { return x*17+73; }
static INTERNAL __attribute__((section(".noinstr.text"))) long rt_min_noinstr(long x) { return x+STEP; }
static INTERNAL long rt_min_bridge(long x) { return rt_min_noinstr(x); }
#ifdef POINTER_HOLDERS
/* Keep the original indirect calls in optimized IR. Both existing entries
 * hold private callbacks through nested storage, rather than direct calls. */
static struct { long (*volatile methods[2])(long); } rt_min_held[2] = {
 {{rt_min_bridge,rt_min_noinstr}}, {{rt_min_noinstr,rt_min_bridge}}
};
ENTRY long rt_min_a(long x) { return rt_min_held[x&1].methods[(x>>1)&1](x)+rt_min_inline(x); }
ENTRY long rt_min_b(long x) { return rt_min_held[(x>>1)&1].methods[x&1](x)+2; }
#else
ENTRY long rt_min_a(long x) { return rt_min_bridge(x)+rt_min_inline(x); }
ENTRY long rt_min_b(long x) { return rt_min_bridge(x)+2; }
#endif
ENTRY long rt_min_c(long x) { return x+7; }
#ifdef MINIMAL_SOURCE_TABLE
struct rt_min_table {long (*first)(long);long (*second)(long);};
const struct rt_min_table rt_min_operations __attribute__((used)) = {rt_min_a,rt_min_b};
#endif
