/* SPDX-License-Identifier: GPL-2.0-only */
/* Entry adapter; the selected original Linux body is linked as a subprogram. */
#include "rseq_types.h"
extern long __x64_sys_rseq(const struct pt_regs *);
struct rt_rseq_observations { unsigned long long calls,bad; };
struct rt_rseq_observations rt_rseq_observations;
__attribute__((section("fmod_ret/__x64_sys_rseq"),used))
long rt_rseq_entry(unsigned long long *context)
{
 long result=__x64_sys_rseq((const struct pt_regs *)context[0]);
 __sync_fetch_and_add(&rt_rseq_observations.calls,1);
 if(result!=-38)__sync_fetch_and_add(&rt_rseq_observations.bad,1);
 return result;
}
char rt_rseq_license[] __attribute__((section("license"),used))="GPL";
