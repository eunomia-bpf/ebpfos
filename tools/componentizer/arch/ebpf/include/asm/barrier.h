/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_BARRIER_H
#define _ASM_EBPF_BARRIER_H
/* LLVM 18's BPF backend cannot select __atomic_thread_fence. */
extern void bpf_ebpfos_effect_mb(void) __attribute__((section(".ksyms")));
#define mb() bpf_ebpfos_effect_mb()
#define rmb() bpf_ebpfos_effect_mb()
#define wmb() bpf_ebpfos_effect_mb()
#define __smp_mb() bpf_ebpfos_effect_mb()
#define __smp_rmb() bpf_ebpfos_effect_mb()
#define __smp_wmb() bpf_ebpfos_effect_mb()
#include <asm-generic/barrier.h>
#endif
