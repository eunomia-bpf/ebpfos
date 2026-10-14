/* SPDX-License-Identifier: GPL-2.0-only */
/* Independent measurement only; no writes to original kernel objects. */
struct rt_rseq_observer { unsigned long long exits,bad; };
struct rt_rseq_observer rt_rseq_observer;
__attribute__((section("fexit/__x64_sys_rseq"),used)) int rt_rseq_exit(unsigned long long *context)
{
 __sync_fetch_and_add(&rt_rseq_observer.exits,1);
 if((long)context[1]!=-38)__sync_fetch_and_add(&rt_rseq_observer.bad,1);
 return 0;
}
char rt_rseq_observer_license[] __attribute__((section("license"),used))="GPL";
