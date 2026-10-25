/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SWITCH_FIXTURE_H
#define RT_SWITCH_FIXTURE_H
#include "../../runtime/link/compiled/execution.h"
#include "minmax_fixture.h"
#ifdef RT_SWITCH_EFFECTS
#include "../../runtime/link/compiled/effects.h"
#endif
#define RT_SWITCH_SLOTS 3
struct rt_switch_request { unsigned int operation, slot, seed, pad; ebpfos_u64 version, incarnation; };
struct rt_switch_observation { struct rt_observation source; unsigned int first_version, second_version; };
struct rt_switch_provider { struct ebpfos_link_contract contract; ebpfos_u64 version; };
struct rt_switch_data {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
 struct ebpfos_execution_slot slots[RT_SWITCH_SLOTS];
 struct rt_switch_observation observations[RT_SWITCH_SLOTS];
 struct rt_observation benchmarks[2];
 struct rt_switch_provider providers[2];
 struct ebpfos_link_contract required;
 struct ebpfos_link_scan selection;
 struct ebpfos_drain_scan scan;
 unsigned int waiting, released[RT_SWITCH_SLOTS], preentry_waiting, preentry_released, local_errors;
#ifdef RT_SWITCH_EFFECTS
 struct ebpfos_effect_registry exports;
 struct ebpfos_effect_ledger ledgers[2];
 ebpfos_u64 export_targets[2][2];
#endif
};
extern struct rt_switch_data rt_switch_data;
int rt_switch_worker(const struct rt_switch_request *);
int rt_switch_control(const struct rt_switch_request *);
int rt_switch_benchmark(const struct rt_switch_request *);
int rt_segment_v1(const struct rt_switch_request *);
int rt_segment_v2(const struct rt_switch_request *);
int rt_segment_v1_max(const struct rt_switch_request *);
int rt_segment_v2_max(const struct rt_switch_request *);
int rt_switch_hold(unsigned int slot);
int rt_bench_v1(const struct rt_switch_request *);
int rt_bench_v2(const struct rt_switch_request *);
#endif
