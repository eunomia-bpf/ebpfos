/* SPDX-License-Identifier: GPL-2.0-only */
/* Stable observation point: replacing the rseq trampoline can skip its fexit. */
#include "rseq_types.h"
struct rt_rseq_exit_counts {unsigned long long exits,bad;};
struct rt_rseq_exit_counts rt_rseq_exit_counts;
__attribute__((section("tp_btf/sys_exit"),used)) int rt_rseq_exit(unsigned long long *context)
{
 const struct pt_regs *registers=(const struct pt_regs *)context[0];
 if(registers->orig_ax!=334)return 0;
 __sync_fetch_and_add(&rt_rseq_exit_counts.exits,1);
 if((long)context[1]!=-38)__sync_fetch_and_add(&rt_rseq_exit_counts.bad,1);
 return 0;
}
char rt_rseq_observer_license[] __attribute__((section("license"),used))="GPL";
