/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_CURRENT_H
#define _ASM_EBPF_CURRENT_H
struct task_struct;
extern struct task_struct *ebpfos_current_task(void)
  __attribute__((section(".ksyms")));
#define current ebpfos_current_task()
#endif
