/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LAYOUT_FIXTURE_H
#define RT_LAYOUT_FIXTURE_H
#include "../../runtime/link/compiled/migration.h"
#ifdef RT_LAYOUT_ARRIVALS
#include "../../runtime/link/compiled/arrival.h"
#endif
/* Stable handover storage has no owned source-layout or by-value container. */
struct rt_layout_request { unsigned int operation, slot, seed, method;
#ifdef RT_LAYOUT_ARRIVALS
 ebpfos_u64 acceptance;
#endif
};
struct rt_layout_provider { struct ebpfos_link_contract contract; ebpfos_u64 version, targets[2]; };
struct rt_layout_control_data {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
 struct ebpfos_execution_slot slots[3];
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_scan selection;
 struct rt_layout_provider providers[2];
 struct ebpfos_effect_ledger ledgers[2];
 struct ebpfos_migration_preparation preparation;
 struct ebpfos_migration_domain domain;
 ebpfos_u64 stale_token; /* Test-owned delayed migration command. */
 struct ebpfos_effect_ledger unrelated; /* Test-owned independent preparation. */
 unsigned int waiting, released[3], first[3], second[3], returned[3], calls[3];
#ifdef RT_LAYOUT_ARRIVALS
 /* Stable scalar input and owned object index; no layout-dependent address. */
 struct ebpfos_arrival_record arrivals[3];
#endif
};
extern struct rt_layout_control_data rt_layout_control_data;
int rt_layout_worker(const struct rt_layout_request *);
int rt_layout_manager(const struct rt_layout_request *);
int rt_layout_hold(unsigned int);
int rt_layout_segment_v1_min(const struct rt_layout_request *);
int rt_layout_segment_v1_max(const struct rt_layout_request *);
int rt_layout_segment_v2_min(const struct rt_layout_request *);
int rt_layout_segment_v2_max(const struct rt_layout_request *);
#endif
