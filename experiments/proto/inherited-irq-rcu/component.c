// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern void bpf_local_irq_save(unsigned long *flags) __ksym;
extern void bpf_local_irq_restore(unsigned long *flags) __ksym;
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;

SEC("socket")
unsigned component(struct __sk_buff *ctx)
{
#if defined(IRQ_PAIR) || defined(IRQ_LEAK)
 unsigned long flags;
 bpf_local_irq_save(&flags);
#ifdef IRQ_PAIR
 bpf_local_irq_restore(&flags);
#endif
#elif defined(IRQ_FORGED)
 unsigned long flags = 0;
 bpf_local_irq_restore(&flags);
#elif defined(RCU_PAIR) || defined(RCU_LEAK)
 bpf_rcu_read_lock();
#ifdef RCU_PAIR
 bpf_rcu_read_unlock();
#endif
#elif defined(RCU_UNLOCK)
 bpf_rcu_read_unlock();
#endif
 return ((ctx->len * 33) ^ 7) & 0x7fffffff;
}
char component_license[] SEC("license") = "GPL";
