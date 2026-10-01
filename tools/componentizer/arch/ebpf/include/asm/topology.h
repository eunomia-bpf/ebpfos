/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_TOPOLOGY_H
#define _ASM_EBPF_TOPOLOGY_H

#include <asm-generic/topology.h>

struct cpumask;
extern const struct cpumask *cpumask_of_node(int node);

#endif
