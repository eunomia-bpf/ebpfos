/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_BARRIER_H
#define _ASM_EBPF_BARRIER_H
/* LLVM 18's BPF backend cannot select __atomic_thread_fence. A runtime
 * primitive is required; this declaration intentionally remains unresolved. */
extern void ebpfos_arch_mb(void) __attribute__((section(".ksyms")));
#define mb() ebpfos_arch_mb()
#define rmb() ebpfos_arch_mb()
#define wmb() ebpfos_arch_mb()
#define __smp_mb() ebpfos_arch_mb()
#define __smp_rmb() ebpfos_arch_mb()
#define __smp_wmb() ebpfos_arch_mb()
#include <asm-generic/barrier.h>
#endif
