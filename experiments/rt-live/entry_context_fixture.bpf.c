// SPDX-License-Identifier: GPL-2.0-only
/* Cold-link safety controls only. Never publish these synthetic bodies. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

#ifndef RT_CONTEXT_CASE
#define RT_CONTEXT_CASE 0
#endif

static __always_inline unsigned long restricted_helper(void)
{
 return bpf_ktime_get_ns();
}

#if RT_CONTEXT_CASE == 2
static __noinline unsigned long callee(unsigned long value)
{
 return value + restricted_helper();
}
#endif

#if RT_CONTEXT_CASE >= 3 && RT_CONTEXT_CASE <= 6
static long callback(__u32 index, void *context)
{
#if RT_CONTEXT_CASE == 4 || RT_CONTEXT_CASE == 6
 return restricted_helper() != index;
#else
 return index != 0;
#endif
}
#endif

__noinline unsigned long randomize_page(unsigned long start, unsigned long range)
{
#if RT_CONTEXT_CASE == 1
 return start + range + restricted_helper();
#elif RT_CONTEXT_CASE == 2
 return callee(start) + range;
#elif RT_CONTEXT_CASE == 3 || RT_CONTEXT_CASE == 4
 return start + range + bpf_loop(2, callback, 0, 0);
#elif RT_CONTEXT_CASE == 5 || RT_CONTEXT_CASE == 6
 /* Unknown flags prevent stock loop inlining, retaining the function-address
  * edge. Eligibility follows it conservatively even when flags reject a call. */
 return start + range + bpf_loop(2, callback, 0, range);
#else
 return start + range;
#endif
}

SEC("syscall") int context_fixture(void *context)
{
 /* Every object contains the same disallowed helper in its diagnostic entry.
  * Cases 1, 2, 4 and 6 also reach it from the selected native export. */
 return randomize_page(0, 1) + restricted_helper();
}
char LICENSE[] SEC("license") = "GPL";
