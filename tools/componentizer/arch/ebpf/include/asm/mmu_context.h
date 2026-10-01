/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_MMU_CONTEXT_H
#define _ASM_EBPF_MMU_CONTEXT_H
struct mm_struct;
struct task_struct;
extern void ebpfos_arch_switch_mm(struct mm_struct *, struct mm_struct *,
                                  struct task_struct *)
  __attribute__((section(".ksyms")));
#define switch_mm(prev, next, task) ebpfos_arch_switch_mm(prev, next, task)
#include <asm-generic/mmu_context.h>
#endif
