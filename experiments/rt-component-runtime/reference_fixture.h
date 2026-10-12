/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_REFERENCE_FIXTURE_H
#define RT_REFERENCE_FIXTURE_H
#include "load_fixture.h"
#include "../../runtime/compiled/program.h"
#include "pcpu_types.h"
#ifdef RT_REFERENCE_EFFECTS
#include "../../runtime/compiled/program_effects.h"
#endif
struct rt_reference_data {
 struct rt_load_data load;
 struct ebpfos_program_owner owner;
#ifdef RT_REFERENCE_EFFECTS
 struct ebpfos_program_registration registrations[2];
 struct ebpfos_program_effect_domain domain;
 struct ebpfos_effect_registry registry;
#else
 struct ebpfos_program_reference references[2];
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
#endif
 struct ebpfos_execution_slot slots[2];
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_scan selection;
 struct ebpfos_link_contract contract;
 long long result;
};
enum rt_reference_operation { RT_REF_LOAD,RT_REF_SELECT,RT_REF_CLOSE,RT_REF_SCAN,RT_REF_PUBLISH,
 RT_REF_RELEASE,RT_REF_BEGIN,RT_REF_CHANGE,RT_REF_REOPEN,RT_REF_INITIALIZE,RT_REF_REMOVE,
 RT_REF_LEDGER_PREPARE,RT_REF_LEDGER_DAMAGE,RT_REF_LEDGER_REPAIR,RT_REF_LEDGER_REMOVE,
 RT_REF_REGISTRY_DAMAGE };
struct rt_reference_request { unsigned int operation,index,from,to;ebpfos_u64 expected; };
struct rt_reference_hold { unsigned long long entered,stop,turns,timed_out; };
struct rt_reference_call { struct pcpu_block_md block; unsigned int start,end,hold,before,after; };
extern struct rt_reference_data rt_reference_data;
extern volatile struct rt_reference_hold rt_reference_hold;
extern struct pcpu_block_md rt_reference_owned;
int rt_reference_manager(const struct rt_reference_request *);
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
#endif
