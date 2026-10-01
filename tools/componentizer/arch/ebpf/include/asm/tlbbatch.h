/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_TLBBATCH_H
#define _ASM_EBPF_TLBBATCH_H

#include <linux/cpumask.h>

struct arch_tlbflush_unmap_batch {
	struct cpumask cpumask;
	bool unmapped_pages;
};

#endif
