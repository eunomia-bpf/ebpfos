/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_SPINLOCK_TYPES_H
#define _ASM_EBPF_SPINLOCK_TYPES_H
typedef struct { unsigned long handle; } arch_spinlock_t;
typedef struct { unsigned long handle; } arch_rwlock_t;
#define __ARCH_SPIN_LOCK_UNLOCKED { 0 }
#define __ARCH_RW_LOCK_UNLOCKED { 0 }
#endif
