/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _EBPF_ARCH_LINUX_WAIT_H
#define _EBPF_ARCH_LINUX_WAIT_H
#include_next <linux/wait.h>

/* The arch port expresses the locked wait before the LLVM lowering pass. */
extern int ebpfos_arch_wait_locked(unsigned long handle, unsigned int slot);
extern int bpf_ebpfos_effect_wait_locked(u64 handle, u32 slot)
  __attribute__((section(".ksyms")));
static __attribute__((used, __always_inline__)) inline int
ebpfos_arch_wait_effect(unsigned long handle, unsigned int slot)
{
	return bpf_ebpfos_effect_wait_locked(handle, slot);
}

#undef wait_event_interruptible_locked_irq
#define wait_event_interruptible_locked_irq(wq, condition) ({             \
	__auto_type __ebpfos_wq = &(wq);                                    \
	int __ebpfos_ret = 0;                                                \
	while (!(condition)) {                                               \
		__ebpfos_ret = ebpfos_arch_wait_locked(                       \
			__ebpfos_wq->lock.rlock.raw_lock.handle, 0);             \
		if (__ebpfos_ret)                                            \
			break;                                                \
	}                                                                    \
	__ebpfos_ret;                                                        \
})

#undef wait_event_interruptible_locked
#define wait_event_interruptible_locked(wq, condition) \
	wait_event_interruptible_locked_irq(wq, condition)
#endif
