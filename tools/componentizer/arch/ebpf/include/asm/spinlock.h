/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_SPINLOCK_H
#define _ASM_EBPF_SPINLOCK_H
#include <asm/spinlock_types.h>
extern int bpf_ebpfos_effect_lock(unsigned long)
  __attribute__((section(".ksyms")));
extern int bpf_ebpfos_effect_unlock(unsigned long)
  __attribute__((section(".ksyms")));
extern void __bpf_trap(void) __attribute__((section(".ksyms")));
extern int ebpfos_arch_spin_trylock(unsigned long)
  __attribute__((section(".ksyms")));
extern int ebpfos_arch_spin_is_locked(unsigned long)
  __attribute__((section(".ksyms")));
static inline void arch_spin_lock(arch_spinlock_t *lock)
{ if (bpf_ebpfos_effect_lock(lock->handle)) __bpf_trap(); }
static inline void arch_spin_unlock(arch_spinlock_t *lock)
{ if (bpf_ebpfos_effect_unlock(lock->handle)) __bpf_trap(); }
static inline int arch_spin_trylock(arch_spinlock_t *lock)
{ return ebpfos_arch_spin_trylock(lock->handle); }
static inline int arch_spin_is_locked(arch_spinlock_t *lock)
{ return ebpfos_arch_spin_is_locked(lock->handle); }
static inline void arch_read_lock(arch_rwlock_t *lock)
{ if (bpf_ebpfos_effect_lock(lock->handle)) __bpf_trap(); }
static inline void arch_read_unlock(arch_rwlock_t *lock)
{ if (bpf_ebpfos_effect_unlock(lock->handle)) __bpf_trap(); }
static inline void arch_write_lock(arch_rwlock_t *lock)
{ arch_read_lock(lock); }
static inline void arch_write_unlock(arch_rwlock_t *lock)
{ arch_read_unlock(lock); }
static inline int arch_read_trylock(arch_rwlock_t *lock)
{ return ebpfos_arch_spin_trylock(lock->handle); }
static inline int arch_write_trylock(arch_rwlock_t *lock)
{ return ebpfos_arch_spin_trylock(lock->handle); }
#endif
