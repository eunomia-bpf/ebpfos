/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_UPROBES_H
#define _ASM_EBPF_UPROBES_H

typedef u8 uprobe_opcode_t;

struct arch_uprobe;

/* Private arch state; native task state must be accessed through a handle. */
struct arch_uprobe_task {
	unsigned long state;
};

#endif
