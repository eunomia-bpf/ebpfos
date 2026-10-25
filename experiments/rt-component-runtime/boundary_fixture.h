/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_BOUNDARY_FIXTURE_H
#define RT_BOUNDARY_FIXTURE_H
#include "../../runtime/link/compiled/execution.h"
#include "minmax_fixture.h"
#define RT_BOUNDARY_SLOTS 3
struct rt_boundary_request {
 unsigned int operation, slot, seed, pad;
 ebpfos_u64 version, incarnation;
};
struct rt_boundary_data {
 struct ebpfos_execution_inventory inventory;
#ifdef RT_ADMISSION_TEST
 struct ebpfos_entry_binding binding;
 unsigned int preentry_waiting, preentry_released;
#endif
 struct ebpfos_execution_slot slots[RT_BOUNDARY_SLOTS];
 struct rt_observation observations[RT_BOUNDARY_SLOTS];
 unsigned int waiting, released[RT_BOUNDARY_SLOTS], local_errors;
 struct ebpfos_drain_scan scan;
};
extern struct rt_boundary_data rt_boundary_data;
int rt_boundary_worker(const struct rt_boundary_request *);
int rt_boundary_control(const struct rt_boundary_request *);
#endif
