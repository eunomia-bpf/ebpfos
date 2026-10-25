/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ENTRY_SET_FIXTURE_H
#define RT_ENTRY_SET_FIXTURE_H
#include "../../runtime/link/compiled/entry_set.h"
#ifdef RT_SET_EFFECTS
#include "../../runtime/link/compiled/entry_set_effects.h"
#ifdef RT_REFERENCE_LAYOUT
#include "../../runtime/link/compiled/entry_set_migration.h"
#include "pcpu_types.h"
#endif
#endif
#ifdef RT_REFERENCE_ARRIVALS
#include "../../runtime/link/compiled/arrival.h"
#endif
#ifdef RT_REFERENCE_CONCURRENT
#define RT_SET_ACTORS 3
#else
#define RT_SET_ACTORS 2
#endif
#define RT_SET_INSTRUCTIONS 4096
/* Transport capacity only; preparation refuses larger roots. */
struct rt_entry_set_data {
 struct ebpfos_entry_set_loader loader;
#ifdef RT_SET_EFFECTS
 struct ebpfos_entry_set_registration candidate_registration,active_registration;
 struct ebpfos_program_effect_domain domain;
#ifdef RT_REFERENCE_LAYOUT
 struct ebpfos_entry_set_migration migration;
#else
 struct ebpfos_effect_registry registry;
#endif
#else
 struct ebpfos_entry_set active;
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
#endif
 struct ebpfos_entry_set_member members[2],active_members[2];
 struct ebpfos_execution_slot slots[RT_SET_ACTORS];
#ifdef RT_REFERENCE_ARRIVALS
 struct ebpfos_arrival_record arrivals[RT_SET_ACTORS];
#endif
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_contract contract;
 struct ebpfos_link_scan selection;
 struct ebpfos_program_description description;
 struct bpf_insn instructions[RT_SET_INSTRUCTIONS];
 struct bpf_func_info functions[32];
 long long result;
#ifdef RT_REFERENCE_HANDOVER
 unsigned runtime_before,runtime_after,runtime_continuation;
#endif
};
enum rt_entry_set_operation { RT_SET_BEGIN,RT_SET_LOAD,RT_SET_FINISH,RT_SET_SELECT,
 RT_SET_PUBLISH,RT_SET_SAVE,RT_SET_CLOSE,RT_SET_CLEAR,RT_SET_GATE,RT_SET_REOPEN,
 RT_SET_SCAN,RT_SET_RETIRE,RT_SET_ENTER,RT_SET_CHANGE,
 RT_SET_LEDGER_PREPARE,RT_SET_LEDGER_DAMAGE,RT_SET_REGISTRY_DAMAGE,RT_SET_LEDGER_REPEAT,RT_SET_RETIRE_RAW,
 RT_SET_MIG_BEGIN,RT_SET_MIG_COPY,RT_SET_MIG_PUBLISH,RT_SET_MIG_ABORT,RT_SET_MIG_PREFIX,
 RT_SET_ARRIVAL_ACCEPT,RT_SET_ARRIVAL_BEGIN,RT_SET_ARRIVAL_COMPLETE,RT_SET_RUNTIME_HOLD,RT_SET_PCPU_INITIALIZE,
 RT_SET_COMPLETION_PAIR,RT_SET_ARRIVAL_DEFER };
#ifdef RT_REFERENCE_RACING
#define RT_SET_REQUEST_QUALIFIER
#else
#define RT_SET_REQUEST_QUALIFIER const
#endif
struct rt_entry_set_request { unsigned int operation,index,active,from,to;ebpfos_u64 expected;
#ifdef RT_REFERENCE_RACING
 long long response;
#endif
};
#if defined(EBPFOS_TEST_MIGRATION_ABORT_HOLD) || defined(RT_REFERENCE_ABORT_COMMAND)
struct rt_abort_hold {ebpfos_u64 armed,entered,stop,timed_out;};
extern volatile struct rt_abort_hold rt_abort_hold;
#endif
extern struct rt_entry_set_data rt_entry_set_data;
int rt_entry_set_manager(RT_SET_REQUEST_QUALIFIER struct rt_entry_set_request *);
static inline struct ebpfos_entry_set *rt_set_candidate(struct rt_entry_set_data *data)
{
#ifdef RT_SET_EFFECTS
 if(data->candidate_registration.set.handle)return &data->candidate_registration.set;
#endif
 return &data->loader.set;
}
static inline struct ebpfos_entry_set *rt_set_active(struct rt_entry_set_data *data)
{
#ifdef RT_SET_EFFECTS
 return &data->active_registration.set;
#else
 return &data->active;
#endif
}
static inline struct ebpfos_execution_inventory *rt_set_inventory(struct rt_entry_set_data *data)
{
#ifdef RT_SET_EFFECTS
 return &data->domain.inventory;
#else
 return &data->inventory;
#endif
}
static inline struct ebpfos_entry_binding *rt_set_binding(struct rt_entry_set_data *data)
{
#ifdef RT_SET_EFFECTS
 return &data->domain.binding;
#else
 return &data->binding;
#endif
}
#ifdef RT_SET_EFFECTS
static inline struct ebpfos_effect_registry *rt_set_registry(struct rt_entry_set_data *data)
{
#ifdef RT_REFERENCE_LAYOUT
 return &data->migration.transaction.exports;
#else
 return &data->registry;
#endif
}
#endif
#endif
