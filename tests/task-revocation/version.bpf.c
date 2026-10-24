// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "native.h"
#ifdef RT_TEST_REVOKE
extern int bpf_ebpfos_task_view_revoke(void) __ksym;
extern void bpf_test_task_revocation_hold(void) __ksym;
#endif
#ifdef RT_TEST_CALLBACK
static long visit(__u32 index,void *context){return 0;}
#endif
__noinline long __x64_sys_sched_get_priority_min(const struct pt_regs *regs)
{
 asm volatile("" : : "r"(regs) : "memory");
#if defined(RT_TEST_CALLBACK)
 bpf_loop(1,visit,(void *)0,0);return 2;
#elif defined(RT_TEST_REVOKE)
 int error=bpf_ebpfos_task_view_revoke();
 if(error)return error;
 bpf_test_task_revocation_hold();
 return -34;
#else
 return 2;
#endif
}
SEC("syscall") int entry(void *context)
{volatile struct pt_regs regs={};return __x64_sys_sched_get_priority_min((const struct pt_regs *)&regs);}
char LICENSE[] SEC("license")="GPL";
