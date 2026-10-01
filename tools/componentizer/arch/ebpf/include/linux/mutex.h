/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _EBPF_ARCH_MUTEX_H
#define _EBPF_ARCH_MUTEX_H
#include_next <linux/mutex.h>

#undef __MUTEX_INITIALIZER
#define __MUTEX_INITIALIZER(lockname) { .handle = 0 }

extern u64 bpf_ebpfos_effect_current_handle(void)
  __attribute__((section(".ksyms")));
extern u64 bpf_ebpfos_effect_mutex_new(u64 scope)
  __attribute__((section(".ksyms")));
extern int bpf_ebpfos_effect_mutex_lock(u64 scope, u64 key)
  __attribute__((section(".ksyms")));
extern int bpf_ebpfos_effect_mutex_unlock(u64 scope, u64 key)
  __attribute__((section(".ksyms")));
extern void bpf_throw(u64 error)
  __attribute__((section(".ksyms"), noreturn));

static __attribute__((used, __always_inline__)) inline void ebpfos_arch_mutex_init(struct mutex *lock)
{
	lock->handle = bpf_ebpfos_effect_mutex_new(bpf_ebpfos_effect_current_handle());
	if (!lock->handle)
		bpf_throw(-12L);
}

static __attribute__((used, __always_inline__)) inline void ebpfos_arch_mutex_lock_effect(unsigned long key)
{
	int error = bpf_ebpfos_effect_mutex_lock(bpf_ebpfos_effect_current_handle(), key);
	if (error)
		bpf_throw(error);
}

static __attribute__((used, __always_inline__)) inline void ebpfos_arch_mutex_unlock_effect(unsigned long key)
{
	int error = bpf_ebpfos_effect_mutex_unlock(bpf_ebpfos_effect_current_handle(), key);
	if (error)
		bpf_throw(error);
}

#undef mutex_init
#define mutex_init(lock) ebpfos_arch_mutex_init(lock)
#endif
