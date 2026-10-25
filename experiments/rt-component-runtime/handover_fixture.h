/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_HANDOVER_FIXTURE_H
#define RT_HANDOVER_FIXTURE_H
#include "../../runtime/link/compiled/execution.h"
struct rt_handover_request { unsigned int operation, slot, seed, pad; ebpfos_u64 incarnation; };
struct rt_handover_provider { struct ebpfos_link_contract contract; ebpfos_u64 version; };
struct rt_handover_data {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
 struct ebpfos_execution_slot slots[2];
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_scan selection;
 struct rt_handover_provider providers[2];
 struct ebpfos_link_contract required;
 unsigned int first,second,waiting,released,drivers,finished;
};
extern struct rt_handover_data rt_handover_data;
int rt_handover_worker(const struct rt_handover_request *);
int rt_handover_manager(const struct rt_handover_request *);
int rt_runtime_hold(void);
long long rt1_rt_runtime_driver(unsigned int operation);
long long rt2_rt_runtime_driver(unsigned int operation);
#endif
