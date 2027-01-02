// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "context_contract_fixture.h"
extern unsigned long f8_native_probe(void) __ksym;
extern unsigned long f8_native_drop(void) __ksym;
extern unsigned long f8_native_rcu_exit(void) __ksym;
extern unsigned long f8_native_rcu_enter(void) __ksym;
static __always_inline unsigned long selected(void)
{
#if CASE == 1
 f8_native_drop();
#elif CASE == 2
 f8_native_rcu_exit();
#elif CASE == 3
 f8_native_rcu_exit();f8_native_rcu_enter();
#endif
 return f8_native_probe()+F8_SELECTED;
}
#define BODY __attribute__((noinline,optnone))
BODY unsigned long f8_task(unsigned long nonce) { return selected()+nonce; }
BODY unsigned long f8_softirq(unsigned long nonce) { return selected()+nonce; }
BODY unsigned long f8_hardirq(unsigned long nonce) { return selected()+nonce; }
SEC("component/f8_task") unsigned long task_entry(unsigned long *context) { return f8_task(0); }
SEC("component/f8_softirq") unsigned long soft_entry(unsigned long *context) { return f8_softirq(0); }
SEC("component/f8_hardirq") unsigned long hard_entry(unsigned long *context) { return f8_hardirq(0); }
char LICENSE[] SEC("license")="GPL";
