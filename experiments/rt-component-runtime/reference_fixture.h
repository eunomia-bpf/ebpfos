/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_REFERENCE_FIXTURE_H
#define RT_REFERENCE_FIXTURE_H
#include "load_fixture.h"
#include "../../runtime/compiled/program.h"
#include "pcpu_types.h"
struct rt_reference_data {
 struct rt_load_data load;
 struct ebpfos_program_owner owner;
 struct ebpfos_program_reference references[2];
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_execution_slot slots[2];
 struct ebpfos_entry_binding binding;
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_scan selection;
 struct ebpfos_link_contract contract;
 long long result;
};
enum rt_reference_operation { RT_REF_LOAD,RT_REF_SELECT,RT_REF_CLOSE,RT_REF_SCAN,RT_REF_PUBLISH,
 RT_REF_RELEASE,RT_REF_BEGIN,RT_REF_CHANGE,RT_REF_REOPEN,RT_REF_INITIALIZE,RT_REF_REMOVE };
struct rt_reference_request { unsigned int operation,index,from,to;ebpfos_u64 expected; };
struct rt_reference_hold { unsigned long long entered,stop,turns,timed_out; };
struct rt_reference_call { struct pcpu_block_md block; unsigned int start,end,hold,before,after; };
extern struct rt_reference_data rt_reference_data;
extern volatile struct rt_reference_hold rt_reference_hold;
extern struct pcpu_block_md rt_reference_owned;
int rt_reference_manager(const struct rt_reference_request *);
#endif
