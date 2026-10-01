/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_PTRACE_H
#define _ASM_EBPF_PTRACE_H
struct pt_regs { unsigned long opaque[16]; };
struct task_struct;
extern int ebpfos_user_mode(const struct pt_regs *)
  __attribute__((section(".ksyms")));
extern struct pt_regs *ebpfos_task_pt_regs(struct task_struct *)
  __attribute__((section(".ksyms")));
#define user_mode(regs) ebpfos_user_mode(regs)
#define task_pt_regs(task) ebpfos_task_pt_regs(task)
#endif
