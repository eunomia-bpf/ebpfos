/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_VM_FIXTURE_H
#define RT_VM_FIXTURE_H
#include "../../runtime/link/compiled/execution.h"
#ifdef RT_VM_EFFECTS
#include "../../runtime/link/compiled/effects.h"
#endif
#ifdef RT_VM_ARRIVALS
#include "../../runtime/link/compiled/arrival.h"
#define RT_VM_ARRIVAL_SLOTS 3
#endif
#define RT_VM_SLOTS 3
struct rt_vm_request {
 unsigned int operation,slot,hold,pad;
 ebpfos_u64 flags;
 long long pages;
};
struct rt_vm_observation {
 ebpfos_u64 total,exec,stack,data,calls;
 unsigned int first,second;
};
struct rt_vm_provider { struct ebpfos_link_contract contract; ebpfos_u64 version; };
struct rt_vm_data {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
 struct ebpfos_execution_slot slots[RT_VM_SLOTS];
 struct rt_vm_observation observations[RT_VM_SLOTS];
 struct rt_vm_provider providers[2];
 struct ebpfos_link_contract required;
 struct ebpfos_link_scan selection;
 struct ebpfos_drain_scan scan;
#ifdef RT_VM_ARRIVALS
 struct ebpfos_arrival_record arrivals[RT_VM_ARRIVAL_SLOTS];
#endif
#ifdef RT_VM_EFFECTS
 struct ebpfos_effect_registry exports;
 struct ebpfos_effect_ledger ledgers[2];
#endif
 unsigned int waiting,released[RT_VM_SLOTS];
};
extern struct rt_vm_data rt_vm_data;
int rt_vm_worker(const struct rt_vm_request *);
int rt_vm_manager(const struct rt_vm_request *);
int rt_vm_hold(unsigned int slot);
int rt_vm_segment_v1(const struct rt_vm_request *);
int rt_vm_segment_v2(const struct rt_vm_request *);
#endif
