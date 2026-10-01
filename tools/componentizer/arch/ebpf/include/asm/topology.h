/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_TOPOLOGY_H
#define _ASM_EBPF_TOPOLOGY_H

#include <asm-generic/topology.h>

struct cpumask;
#ifdef CONFIG_NUMA
extern const struct cpumask *cpumask_of_node(int node);
#endif

#endif
