/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_SMP_H
#define _ASM_EBPF_SMP_H
extern int ebpfos_arch_cpu_id(void) __attribute__((section(".ksyms")));
#define raw_smp_processor_id() ebpfos_arch_cpu_id()
#endif
