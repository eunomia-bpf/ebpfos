// SPDX-License-Identifier: GPL-2.0
extern void bpf_rcu_read_lock(void) __attribute__((section(".ksyms")));
extern void bpf_rcu_read_unlock(void) __attribute__((section(".ksyms")));

__attribute__((section("socket")))
unsigned component(void *context)
{
#if defined(PAIR) || defined(LEAK)
 bpf_rcu_read_lock();
#endif
#if defined(PAIR) || defined(UNLOCK)
 bpf_rcu_read_unlock();
#endif
 return 74565;
}
