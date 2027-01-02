// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Private storage for the instruction-family control, outside the gitlink. */
#include <linux/percpu.h>
struct ebpfos_percpu_store_sample {
	unsigned long before;
	unsigned char byte, neighbor;
	unsigned short half;
	unsigned int word;
	unsigned long full, after;
};
DEFINE_PER_CPU(struct ebpfos_percpu_store_sample, ebpfos_percpu_store_sample);
