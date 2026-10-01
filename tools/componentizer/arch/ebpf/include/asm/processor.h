/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_PROCESSOR_H
#define _ASM_EBPF_PROCESSOR_H
/* task_struct.thread is trailing and must stay opaque to a component. */
struct thread_struct { unsigned char opaque; };
extern void ebpfos_cpu_relax(void) __attribute__((section(".ksyms")));
#define cpu_relax() ebpfos_cpu_relax()
#endif
