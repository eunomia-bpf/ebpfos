/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_REFERENCE_FIXTURE_H
#define RT_REFERENCE_FIXTURE_H
#include "load_fixture.h"
#include "../../runtime/link/compiled/program.h"
#include "reference_call.h"
#ifdef RT_REGISTERED_ARRIVALS
#include "../../runtime/link/compiled/registered_arrival.h"
#endif
#ifdef RT_REGISTERED_ENTRY
#include "../../runtime/link/compiled/registered_entry.h"
#endif
#ifdef RT_REFERENCE_STORAGE
#include "../../runtime/link/compiled/storage.h"
#endif
#if defined(RT_REFERENCE_DATA_ARRIVALS) || defined(RT_REGISTERED_STORAGE)
#include "../../runtime/link/compiled/storage_arrivals.h"
#endif
#if defined(RT_REFERENCE_ARRIVALS) || defined(RT_REGISTERED_ARRIVALS)
#include "../../runtime/link/compiled/arrival.h"
#endif
#ifdef RT_REFERENCE_EFFECTS
#include "../../runtime/link/compiled/program_effects.h"
#endif
#ifdef RT_REFERENCE_LAYOUT
#include "../../runtime/link/compiled/program_migration.h"
#endif
struct rt_reference_data {
 struct rt_load_data load;
 struct ebpfos_program_owner owner;
#ifdef RT_REFERENCE_STORAGE
 struct ebpfos_storage_owner storage_owner;
 struct ebpfos_storage_reference storage;
#ifdef RT_STORAGE_ROTATION
 struct ebpfos_storage_reference storage_replacement;
#endif
#if defined(RT_REFERENCE_DATA_ARRIVALS) || defined(RT_REGISTERED_STORAGE)
 struct ebpfos_storage_scan data_scan;
#endif
#endif
#ifdef RT_REFERENCE_EFFECTS
 struct ebpfos_program_registration registrations[2];
 struct ebpfos_program_effect_domain domain;
#ifdef RT_REFERENCE_LAYOUT
 struct ebpfos_program_migration migration;
#else
 struct ebpfos_effect_registry registry;
#endif
#else
 struct ebpfos_program_reference references[2];
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
#endif
 struct ebpfos_execution_slot slots[2];
#ifdef RT_REGISTERED_ENTRY
 struct ebpfos_registered_entry registered_entries[2];
#endif
#if defined(RT_REFERENCE_ARRIVALS) || defined(RT_REGISTERED_ARRIVALS)
 struct ebpfos_arrival_record arrivals[2];
#endif
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_scan selection;
 struct ebpfos_link_contract contract;
 long long result;
};
enum rt_reference_operation { RT_REF_LOAD,RT_REF_SELECT,RT_REF_CLOSE,RT_REF_SCAN,RT_REF_PUBLISH,
 RT_REF_RELEASE,RT_REF_BEGIN,RT_REF_CHANGE,RT_REF_REOPEN,RT_REF_INITIALIZE,RT_REF_REMOVE,
 RT_REF_LEDGER_PREPARE,RT_REF_LEDGER_DAMAGE,RT_REF_LEDGER_REPAIR,RT_REF_LEDGER_REMOVE,
 RT_REF_REGISTRY_DAMAGE,RT_REF_MIG_COPY,RT_REF_MIG_ABORT,RT_REF_MIG_PUBLISH,RT_REF_MIG_PREFIX,
 RT_REF_ARRIVAL_ACCEPT,RT_REF_ARRIVAL_BEGIN,RT_REF_ARRIVAL_COMPLETE,
 RT_REF_STORAGE_ACQUIRE,RT_REF_STORAGE_RELEASE,RT_REF_SCAN_ABSENT,RT_REF_ACTIVATE,
 RT_REF_DATA_SCAN,RT_REF_DATA_REMOVE,RT_REF_REGISTERED_BEGIN,RT_REF_REGISTERED_COMPLETE,RT_REF_REGISTERED_DEFER,
 RT_REF_STORAGE_ROTATE,RT_REF_ROTATE_MISSING,RT_REF_ROTATE_CAPACITY,RT_REF_ROTATE_CLOSE_FAILURE,RT_REF_ROTATE_DISCARD,RT_REF_RUNTIME_HOLD };
struct rt_reference_request { unsigned int operation,index,from,to;ebpfos_u64 expected;
#ifdef RT_VM_MANAGER_HANDOVER
 unsigned int runtime_before,runtime_after;
#endif
#if defined(RT_PROGRAM_RETENTION) || defined(RT_REGISTERED_ENTRY)
 long long response;
#endif
#ifdef RT_REGISTERED_ARRIVALS
 struct ebpfos_registered_arrival_entry dispatch;
#endif
};
#if defined(RT_PROGRAM_RETENTION) || defined(RT_REGISTERED_ENTRY)
struct rt_program_hold { ebpfos_u64 armed,entered,stop,timed_out; };
#ifdef RT_PROGRAM_RETENTION
extern volatile struct rt_program_hold rt_program_hold;
#endif
#if defined(RT_REGISTERED_ENTRY) && !defined(RT_REGISTERED_DIRECT)
extern volatile struct rt_program_hold rt_registered_hold;
#endif
#endif
extern struct rt_reference_data rt_reference_data;
int rt_reference_manager(struct rt_reference_request *);
static inline struct ebpfos_program_reference *rt_reference_program(struct rt_reference_data *data,unsigned int index)
{
#ifdef RT_REFERENCE_EFFECTS
 return &data->registrations[index].reference;
#else
 return &data->references[index];
#endif
}
static inline struct ebpfos_execution_inventory *rt_reference_inventory(struct rt_reference_data *data)
{
#ifdef RT_REFERENCE_EFFECTS
 return &data->domain.inventory;
#else
 return &data->inventory;
#endif
}
static inline struct ebpfos_entry_binding *rt_reference_binding(struct rt_reference_data *data)
{
#ifdef RT_REFERENCE_EFFECTS
 return &data->domain.binding;
#else
 return &data->binding;
#endif
}
#ifdef RT_REFERENCE_EFFECTS
static inline struct ebpfos_effect_registry *rt_reference_registry(struct rt_reference_data *data)
{
#ifdef RT_REFERENCE_LAYOUT
 return &data->migration.transaction.exports;
#else
 return &data->registry;
#endif
}
#endif
#endif
